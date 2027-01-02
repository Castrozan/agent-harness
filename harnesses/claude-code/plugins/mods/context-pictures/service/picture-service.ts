import { createHash, randomUUID } from 'node:crypto'
import { appendFileSync, mkdirSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs'
import { userInfo } from 'node:os'

import { type Conversation, SentConversations } from './sent-conversation.ts'
import { keepToolChanges } from './tool-changes.ts'

const { transformAnthropicMessages } = await import(
  `${process.env.PXPIPE_SOURCE_DIRECTORY}/core/library.ts`
)

const MEASURED_CHARACTERS_PER_TOKEN = 2.5
const BILLING_HEADER_OPENING = 'x-anthropic-billing-header'
const SUMMARY_MARK = 'cc_sidecar=reactive-compact'
const FORGET_OLD_MILLISECONDS = 60 * 60_000
const SMALLEST_PICTURED_TOOL_RESULT_CHARACTERS = 4_000
const IDLE_EXIT_MILLISECONDS = 10 * 60_000
const START_DEADLINE_MILLISECONDS = 8_000
const START_POLL_MILLISECONDS = 40
const MAXIMUM_LOG_BYTES = 5_000_000
const MAXIMUM_ANSWER_BYTES = 4_000_000
const PART_LIFETIME_MILLISECONDS = 30_000

const serviceSources = ['picture-service.ts', 'sent-conversation.ts', 'tool-changes.ts']
  .map((name) => readFileSync(`${import.meta.dir}/${name}`, 'utf8'))
  .join('')
const serviceVersion = createHash('sha256')
  .update(`${serviceSources}${import.meta.path}${process.env.PXPIPE_SOURCE_DIRECTORY}${process.env.PXPIPE_GPT_PROFILES}`)
  .digest('hex')
  .slice(0, 12)
const runDirectory = `/tmp/context-pictures-${userInfo().uid}`
const socketPath = `${runDirectory}/${serviceVersion}.sock`
const processIdPath = `${runDirectory}/${serviceVersion}.pid`
const logPath = `${runDirectory}/requests.jsonl`

const sentConversations = new SentConversations(`${runDirectory}/sent`)
const waitingParts = new Map<string, string>()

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

function escapeNonAscii(json: string): string {
  return json.replace(
    /[\u0080-\uffff]/g,
    (character) => `\\u${character.charCodeAt(0).toString(16).padStart(4, '0')}`,
  )
}

function holdPart(part: string): string {
  const partPath = `/parts/${randomUUID()}`
  waitingParts.set(partPath, part)
  setTimeout(() => waitingParts.delete(partPath), PART_LIFETIME_MILLISECONDS)
  return partPath
}

function takePart(partPath: string): string | undefined {
  const part = waitingParts.get(partPath)
  waitingParts.delete(partPath)
  return part
}

async function readRequestBody(request: Request): Promise<Uint8Array | undefined> {
  const partPaths = request.headers.get('x-part-paths')
  if (!partPaths) return request.bytes()
  const parts = partPaths.split(' ').map(takePart)
  return parts.includes(undefined) ? undefined : new TextEncoder().encode(parts.join(''))
}

function answerWithPictures(body: string): Response {
  if (Buffer.byteLength(body) <= MAXIMUM_ANSWER_BYTES) return new Response(body)
  const singleByteBody = escapeNonAscii(body)
  const partPaths: string[] = []
  for (let start = 0; start < singleByteBody.length; start += MAXIMUM_ANSWER_BYTES) {
    partPaths.push(holdPart(singleByteBody.slice(start, start + MAXIMUM_ANSWER_BYTES)))
  }
  return new Response(null, { headers: { 'x-part-paths': partPaths.join(' ') } })
}

function answerWithPart(partPath: string): Response {
  const part = takePart(partPath)
  return new Response(part ?? null, { status: part === undefined ? 404 : 200 })
}

const repeatsStoredPrefix = (thread?: { type: string }, tools?: unknown): boolean =>
  thread?.type === 'continue' && tools !== undefined

function transform(model: string, body: Uint8Array) {
  return transformAnthropicMessages({
    body,
    model,
    options: {
      charsPerToken: MEASURED_CHARACTERS_PER_TOKEN,
      minToolResultChars: SMALLEST_PICTURED_TOOL_RESULT_CHARACTERS,
    },
  })
}

async function repeatSentConversation(conversation: Conversation): Promise<string | undefined> {
  const { model, thread, system } = conversation
  const isSummary = system?.some(({ text }) => text?.startsWith(BILLING_HEADER_OPENING) && text.includes(SUMMARY_MARK))
  if (thread?.type !== 'create' && !isSummary) return undefined
  const repeated = await sentConversations.repeat(conversation, async (message) => {
    const turn = { model, thread: { type: 'continue' }, messages: [message] }
    const { applied, body } = await transform(model, new TextEncoder().encode(JSON.stringify(turn)))
    return applied ? JSON.parse(new TextDecoder().decode(body)).messages[0] : message
  })
  return repeated && JSON.stringify(repeated)
}

function rememberSent(conversation: Conversation, sent: Conversation): void {
  if (conversation.thread?.type === 'create') sentConversations.rememberOpening(conversation, sent)
  if (conversation.thread?.type === 'continue') sentConversations.rememberTurn(conversation.messages, sent.messages)
}

async function pictureRequest(request: Request): Promise<Response> {
  const startedAt = performance.now()
  const body = await readRequestBody(request)
  if (!body) return new Response(null, { status: 404 })
  const conversation = JSON.parse(new TextDecoder().decode(body))
  const { model, thread, tools, messages } = conversation
  const elapsed = () => Math.round(performance.now() - startedAt)
  if (repeatsStoredPrefix(thread, tools)) {
    record({ model, applied: false, reason: 'repeats_stored_prefix', bytesIn: body.length })
    return new Response(null, { status: 204 })
  }
  const repeated = await repeatSentConversation(conversation)
  if (repeated) {
    const pictures = repeated.split('"type":"image"').length - 1
    record({
      model,
      thread: thread?.type,
      applied: true,
      reason: 'repeated',
      pictures,
      bytesIn: body.length,
      bytesOut: repeated.length,
      milliseconds: elapsed(),
    })
    return answerWithPictures(repeated)
  }
  const result = await transform(model, body)
  record({
    model,
    thread: thread?.type,
    applied: result.applied,
    reason: result.reason,
    pictures: result.info.imageCount,
    bytesIn: body.length,
    bytesOut: result.body.length,
    milliseconds: elapsed(),
  })
  if (!result.applied) {
    if (result.reason !== 'unsupported_model') rememberSent(conversation, conversation)
    return new Response(null, { status: 204 })
  }
  const picturedTurns = result.info.collapsedTurns ?? 0
  const pictured = JSON.parse(new TextDecoder().decode(result.body))
  if (picturedTurns > 0) pictured.messages = keepToolChanges(messages, pictured.messages, picturedTurns)
  rememberSent(conversation, request.signal.aborted ? conversation : pictured)
  return answerWithPictures(JSON.stringify(pictured))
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
  sentConversations.forgetOld()
  setInterval(() => sentConversations.forgetOld(), FORGET_OLD_MILLISECONDS)
  let idleExit = setTimeout(() => process.exit(0), IDLE_EXIT_MILLISECONDS)
  Bun.serve({
    unix: socketPath,
    maxRequestBodySize: 64_000_000,
    async fetch(request) {
      clearTimeout(idleExit)
      idleExit = setTimeout(() => process.exit(0), IDLE_EXIT_MILLISECONDS)
      const { pathname } = new URL(request.url)
      if (pathname.startsWith('/parts/')) return answerWithPart(pathname)
      if (request.method !== 'POST') return new Response(null, { status: 204 })
      if (pathname === '/parts') return new Response(holdPart(await request.text()))
      return pathname === '/rejected'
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
