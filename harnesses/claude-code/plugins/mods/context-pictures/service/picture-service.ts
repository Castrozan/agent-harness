import { createHash } from 'node:crypto'
import { appendFileSync, mkdirSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs'
import { userInfo } from 'node:os'

import { keepToolChanges } from './tool-changes.ts'

const { transformAnthropicMessages } = await import(
  `${process.env.PXPIPE_SOURCE_DIRECTORY}/core/library.ts`
)

const IDLE_EXIT_MILLISECONDS = 10 * 60_000
const START_DEADLINE_MILLISECONDS = 8_000
const START_POLL_MILLISECONDS = 40
const MAXIMUM_LOG_BYTES = 5_000_000

const serviceVersion = createHash('sha256')
  .update(`${import.meta.path}${process.env.PXPIPE_SOURCE_DIRECTORY}${process.env.PXPIPE_GPT_PROFILES}`)
  .digest('hex')
  .slice(0, 12)
const runDirectory = `/tmp/context-pictures-${userInfo().uid}`
const socketPath = `${runDirectory}/${serviceVersion}.sock`
const processIdPath = `${runDirectory}/${serviceVersion}.pid`
const logPath = `${runDirectory}/requests.jsonl`

function prepareRunDirectory(): void {
  mkdirSync(runDirectory, { recursive: true, mode: 0o700 })
  const status = statSync(runDirectory)
  if (status.uid !== userInfo().uid || (status.mode & 0o077) !== 0) {
    throw new Error(`${runDirectory} is not private to this user`)
  }
}

async function serviceAnswers(): Promise<boolean> {
  try {
    const response = await fetch('http://context-pictures/', {
      unix: socketPath,
      signal: AbortSignal.timeout(3_000),
    })
    return response.status === 204
  } catch {
    return false
  }
}

function record(entry: Record<string, unknown>): void {
  const isFull = (statSync(logPath, { throwIfNoEntry: false })?.size ?? 0) > MAXIMUM_LOG_BYTES
  if (isFull) rmSync(logPath)
  appendFileSync(logPath, `${JSON.stringify({ at: new Date().toISOString(), ...entry })}\n`)
}

async function recordRejection(request: Request): Promise<Response> {
  record({ ...(await request.json()), reason: 'rejected_by_anthropic' })
  return new Response(null, { status: 204 })
}

async function pictureRequest(request: Request): Promise<Response> {
  const startedAt = performance.now()
  const body = await request.bytes()
  const { model, thread, tools, messages } = JSON.parse(new TextDecoder().decode(body))
  const repeatsStoredPrefix = thread?.type === 'continue' && tools !== undefined
  if (repeatsStoredPrefix) {
    record({ model, applied: false, reason: 'repeats_stored_prefix', bytesIn: body.length })
    return new Response(null, { status: 204 })
  }
  const result = await transformAnthropicMessages({ body, model })
  record({
    model,
    thread: thread?.type,
    applied: result.applied,
    reason: result.reason,
    pictures: result.info.imageCount,
    bytesIn: body.length,
    bytesOut: result.body.length,
    milliseconds: Math.round(performance.now() - startedAt),
  })
  if (!result.applied) return new Response(null, { status: 204 })
  const picturedTurns = result.info.collapsedTurns ?? 0
  if (picturedTurns === 0) return new Response(result.body)
  const pictured = JSON.parse(new TextDecoder().decode(result.body))
  pictured.messages = keepToolChanges(messages, pictured.messages, picturedTurns)
  return Response.json(pictured)
}

function stopUnresponsiveService(): void {
  if (!statSync(processIdPath, { throwIfNoEntry: false })) return
  const processId = readFileSync(processIdPath, 'utf8')
  const { stdout } = Bun.spawnSync(['ps', '-p', processId, '-o', 'command='])
  if (stdout.toString().includes(import.meta.path)) process.kill(Number(processId), 'SIGKILL')
}

async function serve(): Promise<void> {
  prepareRunDirectory()
  if (await serviceAnswers()) return
  stopUnresponsiveService()
  rmSync(socketPath, { force: true })
  writeFileSync(processIdPath, String(process.pid))
  let idleExit = setTimeout(() => process.exit(0), IDLE_EXIT_MILLISECONDS)
  Bun.serve({
    unix: socketPath,
    maxRequestBodySize: 64_000_000,
    fetch(request) {
      clearTimeout(idleExit)
      idleExit = setTimeout(() => process.exit(0), IDLE_EXIT_MILLISECONDS)
      if (request.method !== 'POST') return new Response(null, { status: 204 })
      return new URL(request.url).pathname === '/rejected'
        ? recordRejection(request)
        : pictureRequest(request)
    },
  })
}

async function start(): Promise<void> {
  prepareRunDirectory()
  const deadline = Date.now() + START_DEADLINE_MILLISECONDS
  if (!(await serviceAnswers())) {
    Bun.spawn([process.execPath, '--no-install', import.meta.path, 'serve'], {
      cwd: '/',
      detached: true,
      stdio: ['ignore', 'ignore', 'ignore'],
    }).unref()
    while (!(await serviceAnswers())) {
      if (Date.now() > deadline) throw new Error('the picture service did not start')
      await Bun.sleep(START_POLL_MILLISECONDS)
    }
  }
  console.log(socketPath)
}

await (process.argv[2] === 'serve' ? serve() : start())
