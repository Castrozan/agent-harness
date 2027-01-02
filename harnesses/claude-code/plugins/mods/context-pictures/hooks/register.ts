import type { EngineInterface, HttpResponse, Register } from 'claude-code'
import { writtenAtOnce } from './summary-request.ts'

const PICTURE_SERVICE_COMMAND = '@pictureService@'
const MESSAGES_PATH = /\/v1\/messages(\?|$)/
const PICTURE_TIMEOUT_MILLISECONDS = 10_000
const SERVICE_START_TIMEOUT_MILLISECONDS = 10_000
const MAXIMUM_PART_CHARACTERS = 4_000_000
const REJECTED_REQUEST_STATUSES = [400, 413]

let socketPath: string | undefined
let pendingStart: Promise<void> | undefined

function startPictureService($: EngineInterface): Promise<void> {
  pendingStart ??= $.process
    .run([PICTURE_SERVICE_COMMAND, 'start'], {
      timeoutMs: SERVICE_START_TIMEOUT_MILLISECONDS,
    })
    .then(({ exitCode, stdout }) => {
      socketPath = exitCode === 0 ? stdout.trim() : undefined
    })
    .catch(() => {
      socketPath = undefined
    })
    .finally(() => {
      pendingStart = undefined
    })
  return pendingStart
}

async function fetchParts(
  $: EngineInterface,
  partPaths: string[],
): Promise<string | undefined> {
  const parts = await Promise.all(
    partPaths.map((partPath) =>
      $.http.fetch(`http://context-pictures${partPath}`, {
        socketPath,
        timeoutMs: PICTURE_TIMEOUT_MILLISECONDS,
      }),
    ),
  )
  return parts.every((part) => part.status === 200)
    ? parts.map((part) => part.text).join('')
    : undefined
}

async function readPicturedBody(
  $: EngineInterface,
  response: HttpResponse,
): Promise<string | undefined> {
  if (response.status !== 200) return undefined
  const partPaths = response.headers['x-part-paths']
  return partPaths ? fetchParts($, partPaths.split(' ')) : response.text
}

const endsInsideCharacter = (text: string, end: number): boolean =>
  /[\ud800-\udbff]/.test(text.charAt(end - 1))

function splitBody(body: string): string[] {
  const parts: string[] = []
  let start = 0
  while (start < body.length) {
    const end = start + MAXIMUM_PART_CHARACTERS
    const safeEnd = endsInsideCharacter(body, end) ? end - 1 : end
    parts.push(body.slice(start, safeEnd))
    start = safeEnd
  }
  return parts
}

async function sendBody($: EngineInterface, body: string): Promise<HttpResponse> {
  const post = (path: string, content: string, headers?: Record<string, string>) =>
    $.http.fetch(`http://context-pictures${path}`, {
      method: 'POST',
      body: content,
      headers,
      socketPath,
      timeoutMs: PICTURE_TIMEOUT_MILLISECONDS,
    })
  if (body.length <= MAXIMUM_PART_CHARACTERS) return post('/', body)
  const parts = await Promise.all(splitBody(body).map((part) => post('/parts', part)))
  return post('/', '', { 'x-part-paths': parts.map(({ text }) => text).join(' ') })
}

async function pictureBody($: EngineInterface, body: string): Promise<string | undefined> {
  if (!socketPath) await startPictureService($)
  if (!socketPath) return undefined
  try {
    return await readPicturedBody($, await sendBody($, body))
  } catch {
    socketPath = undefined
    void startPictureService($)
    return undefined
  }
}

const isMessagesRequest = (url: string, body: unknown): body is string =>
  typeof body === 'string' && MESSAGES_PATH.test(url)

const isRejected = (response?: HttpResponse): response is HttpResponse =>
  response !== undefined && REJECTED_REQUEST_STATUSES.includes(response.status)

function reportRejection($: EngineInterface, status: number): void {
  void $.http
    .fetch('http://context-pictures/rejected', {
      method: 'POST',
      body: JSON.stringify({ status }),
      socketPath,
    })
    .catch(() => undefined)
}

export const register: Register = (on) => {
  on('session.start', async ($, e, next) => {
    void startPictureService($)
    return next(e)
  })

  on('http.fetch', async ($, e, next) => {
    const body = e.init?.body
    const isPicturable = next.origin.plugin === 'engine' && isMessagesRequest(e.url, body)
    if (!isPicturable) return next(e)
    const lighterBody = writtenAtOnce(body)
    const picturedBody = (await pictureBody($, lighterBody ?? body)) ?? lighterBody
    if (!picturedBody) return next(e)

    const answer = await next({ ...e, init: { ...e.init, body: picturedBody } })
    if (!isRejected(answer.value)) return answer
    reportRejection($, answer.value.status)
    return next(e)
  }).catch((_$, e, next) => next(e))
}
