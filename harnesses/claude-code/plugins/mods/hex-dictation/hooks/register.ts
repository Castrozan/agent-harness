import type { EngineInterface, Register, Timer } from 'claude-code'

const HEX_COMMAND = '@hexCommand@'
const LONGEST_KEY_REPEAT_GAP_MILLISECONDS = 150
const REPEATS_THAT_MEAN_HOLDING = 2
const SILENCE_THAT_MEANS_RELEASED_MILLISECONDS = 450
const RELEASE_CHECK_INTERVAL_MILLISECONDS = 50
const TRANSCRIPTION_TIMEOUT_MILLISECONDS = 120_000
const HEX_HEARD_NO_SPEECH = 4

type HexReply = { exitCode: number; stdout: string; stderr: string }
type Draft = { text: string; cursor: number }
type VoiceKey = {
  phase: 'idle' | 'recording' | 'transcribing'
  lastPressedAt: number
  quickRepeats: number
  draftAtEarlierPress: Draft
  draftAtLatestPress: Draft
  releaseCheck: Timer | undefined
}

export const withSpacing = (draft: Draft, transcript: string): string => {
  const before = draft.text.slice(0, draft.cursor)
  const after = draft.text.slice(draft.cursor)
  return `${/\S$/.test(before) ? ' ' : ''}${transcript}${/^\S/.test(after) ? ' ' : ''}`
}

export const draftBeforeHold = (earlier: Draft, latest: Draft): Draft => {
  const earlierWithTypedSpace = `${earlier.text.slice(0, earlier.cursor)} ${earlier.text.slice(earlier.cursor)}`
  return latest.text === earlierWithTypedSpace ? earlier : latest
}

async function runHex($: EngineInterface, action: string[]): Promise<HexReply> {
  try {
    return await $.process.run([HEX_COMMAND, 'dictation', ...action], {
      timeoutMs: TRANSCRIPTION_TIMEOUT_MILLISECONDS,
    })
  } catch (failure) {
    return { exitCode: -1, stdout: '', stderr: String(failure) }
  }
}

function reportFailure($: EngineInterface, reply: HexReply): void {
  $.ui.toast(`Hex dictation failed: ${reply.stderr.trim() || `exit ${reply.exitCode}`}`)
}

async function startRecording($: EngineInterface): Promise<boolean> {
  const reply = await runHex($, ['start'])
  if (reply.exitCode === 0) return true
  $.ui.status('Hex: not recording')
  reportFailure($, reply)
  return false
}

async function insertTranscript($: EngineInterface, reply: HexReply): Promise<void> {
  if (reply.exitCode === HEX_HEARD_NO_SPEECH) {
    $.ui.toast('Hex heard no speech')
    return
  }
  const transcript = reply.stdout.trim()
  if (reply.exitCode !== 0 || transcript === '') {
    reportFailure($, reply)
    return
  }
  const draft = await $.prompt.read()
  const filled = await $.prompt.fill({ text: withSpacing(draft, transcript), mode: 'insert' })
  if (!filled.isFilled) $.ui.toast('The prompt was busy; the dictation is in Hex history')
}

async function finishRecording(
  $: EngineInterface,
  voiceKey: VoiceKey,
  started: Promise<boolean>,
): Promise<void> {
  voiceKey.phase = 'transcribing'
  try {
    if (!(await started)) return
    $.ui.status('Hex: transcribing')
    await insertTranscript($, await runHex($, ['stop', '--print']))
  } finally {
    $.ui.status(undefined)
    voiceKey.phase = 'idle'
  }
}

function recordUntilReleased($: EngineInterface, voiceKey: VoiceKey): void {
  voiceKey.phase = 'recording'
  voiceKey.quickRepeats = 0
  $.ui.status('Hex: listening, release to insert')
  const started = startRecording($)
  voiceKey.releaseCheck = $.clock.every(RELEASE_CHECK_INTERVAL_MILLISECONDS, async () => {
    const silence = (await $.clock.now()) - voiceKey.lastPressedAt
    if (voiceKey.phase !== 'recording') return
    if (silence < SILENCE_THAT_MEANS_RELEASED_MILLISECONDS) return
    voiceKey.releaseCheck?.cancel()
    await finishRecording($, voiceKey, started)
  })
}

function forgetQuickRepeats(voiceKey: VoiceKey): void {
  voiceKey.quickRepeats = 0
  voiceKey.lastPressedAt = 0
}

async function notePress($: EngineInterface, voiceKey: VoiceKey): Promise<boolean> {
  const now = await $.clock.now()
  const isQuickRepeat = now - voiceKey.lastPressedAt <= LONGEST_KEY_REPEAT_GAP_MILLISECONDS
  voiceKey.lastPressedAt = now
  return isQuickRepeat
}

function belongsToHeldKey(voiceKey: VoiceKey, isQuickRepeat: boolean): boolean {
  if (voiceKey.phase === 'recording') return true
  return voiceKey.phase === 'transcribing' && isQuickRepeat
}

async function becomesHeld(
  $: EngineInterface,
  voiceKey: VoiceKey,
  isQuickRepeat: boolean,
): Promise<boolean> {
  if (voiceKey.phase !== 'idle') return false
  if (isQuickRepeat) {
    voiceKey.quickRepeats += 1
    return voiceKey.quickRepeats >= REPEATS_THAT_MEAN_HOLDING
  }
  voiceKey.quickRepeats = 0
  voiceKey.draftAtEarlierPress = voiceKey.draftAtLatestPress
  voiceKey.draftAtLatestPress = await $.prompt.read()
  return false
}

async function beginDictation($: EngineInterface, voiceKey: VoiceKey): Promise<void> {
  recordUntilReleased($, voiceKey)
  await $.prompt.fill({
    ...draftBeforeHold(voiceKey.draftAtEarlierPress, voiceKey.draftAtLatestPress),
    mode: 'replace',
  })
}

export const register: Register = (on) => {
  const voiceKey: VoiceKey = {
    phase: 'idle',
    lastPressedAt: 0,
    quickRepeats: 0,
    draftAtEarlierPress: { text: '', cursor: 0 },
    draftAtLatestPress: { text: '', cursor: 0 },
    releaseCheck: undefined,
  }

  on('prompt.edit', async (_$, e, next) => {
    if (e.inputText !== ' ') forgetQuickRepeats(voiceKey)
    return next(e)
  })

  on('ui.key', { component: 'Prompt', action: 'voice:pushToTalk' }, async ($, e, next) => {
    const isQuickRepeat = await notePress($, voiceKey)
    if (belongsToHeldKey(voiceKey, isQuickRepeat)) return {}
    if (!(await becomesHeld($, voiceKey, isQuickRepeat))) return next(e)
    await beginDictation($, voiceKey)
    return {}
  })
}
