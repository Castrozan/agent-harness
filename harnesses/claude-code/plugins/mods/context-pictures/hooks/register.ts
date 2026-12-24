import type { EngineInterface, Register } from 'claude-code'

const PICTURE_SERVICE_COMMAND = '@pictureService@'
const MESSAGES_PATH = /\/v1\/messages(\?|$)/
const PICTURE_TIMEOUT_MILLISECONDS = 10_000
const SERVICE_START_TIMEOUT_MILLISECONDS = 10_000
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

export const register: Register = (on) => {
  on('session.start', async ($, e, next) => {
    void startPictureService($)
    return next(e)
  })

  on('http.fetch', async ($, e, next) => {
    const body = e.init?.body
    if (
      next.origin.plugin !== 'engine' ||
      typeof body !== 'string' ||
      !MESSAGES_PATH.test(e.url)
    ) {
      return next(e)
    }
    if (!socketPath) await startPictureService($)
    if (!socketPath) return next(e)

    let picturedBody: string | undefined
    try {
      const response = await $.http.fetch('http://context-pictures/', {
        method: 'POST',
        body,
        socketPath,
        timeoutMs: PICTURE_TIMEOUT_MILLISECONDS,
      })
      if (response.status === 200) picturedBody = response.text
    } catch {
      socketPath = undefined
      void startPictureService($)
    }
    if (!picturedBody) return next(e)

    const answer = await next({ ...e, init: { ...e.init, body: picturedBody } })
    const isRejected =
      answer.value !== undefined && REJECTED_REQUEST_STATUSES.includes(answer.value.status)
    if (!isRejected) return answer
    void $.http
      .fetch('http://context-pictures/rejected', {
        method: 'POST',
        body: JSON.stringify({ status: answer.value.status }),
        socketPath,
      })
      .catch(() => undefined)
    return next(e)
  }).catch((_$, e, next) => next(e))
}
