import type { Child, EngineInterface, Register, Timer } from "claude-code";

const DICTATION_COMMAND = ["@python@", "@liveDictation@", "@ffmpeg@"];
const LONGEST_KEY_REPEAT_GAP_MILLISECONDS = 150;
const REPEATS_FOLDED_INTO_ONE_EDIT = /^ {2,}/;
const REPEATS_THAT_MEAN_HOLDING = 2;
const RELEASE_CHECK_INTERVAL_MILLISECONDS = 50;
const QUIET_CHECKS_THAT_MEAN_RELEASED = 12;

type Heard = { text: string; final: boolean } | { failure: string };
type Draft = { text: string; cursor: number };
type LiveText = { before: string; written: string };
type VoiceKey = {
  phase: "idle" | "recording" | "transcribing";
  lastPressedAt: number;
  quickRepeats: number;
  quietChecks: number;
};

const withSpacing = (
  before: string,
  transcript: string,
  after: string,
): string =>
  transcript &&
  `${/\S$/.test(before) ? " " : ""}${transcript}${/^\S/.test(after) ? " " : ""}`;

const withoutHeldSpaces = (draft: Draft): Draft => {
  const before = draft.text.slice(0, draft.cursor).replace(/ +$/, "");
  return {
    text: before + draft.text.slice(draft.cursor),
    cursor: before.length,
  };
};

async function* dictationOutput(
  $: EngineInterface,
  token: Child,
): AsyncGenerator<string> {
  while (true) {
    const piece = await $.process.read({ token });
    if ("exit" in piece) return;
    if (piece.stream === "stdout" && "text" in piece) yield piece.text;
  }
}

async function* heardSoFar(
  $: EngineInterface,
  token: Child,
): AsyncGenerator<Heard> {
  let unread = "";
  for await (const text of dictationOutput($, token)) {
    const lines = (unread + text).split("\n");
    unread = lines.pop() ?? "";
    for (const line of lines) yield JSON.parse(line) as Heard;
  }
}

async function rewriteLiveText(
  $: EngineInterface,
  live: LiveText,
  transcript: string,
): Promise<boolean> {
  const box = await $.prompt.read();
  const upToWritten = live.before + live.written;
  if (!box.text.startsWith(upToWritten)) return false;
  const after = box.text.slice(upToWritten.length);
  const written = withSpacing(live.before, transcript, after);
  if (written === live.written) return true;
  const typedPast = Math.max(0, box.cursor - upToWritten.length);
  live.written = written;
  await $.prompt.fill({
    text: live.before + written + after,
    cursor: live.before.length + written.length + typedPast,
    mode: "replace",
  });
  return true;
}

async function writeWhileSpeaking(
  $: EngineInterface,
  token: Child,
  before: string,
): Promise<string> {
  const live: LiveText = { before, written: "" };
  for await (const heard of heardSoFar($, token)) {
    if ("failure" in heard) {
      $.ui.toast(`Dictation failed: ${heard.failure}`);
      return "";
    }
    if (!(await rewriteLiveText($, live, heard.text))) return "";
    if (heard.final) return live.written;
  }
  return "";
}

function watchForRelease(
  $: EngineInterface,
  voiceKey: VoiceKey,
  opened: ReturnType<EngineInterface["process"]["open"]>,
): Timer {
  const releaseCheck = $.clock.every(
    RELEASE_CHECK_INTERVAL_MILLISECONDS,
    async () => {
      voiceKey.quietChecks += 1;
      if (
        voiceKey.phase !== "recording" ||
        voiceKey.quietChecks < QUIET_CHECKS_THAT_MEAN_RELEASED
      )
        return;
      releaseCheck.cancel();
      voiceKey.phase = "transcribing";
      await $.process.end({ token: (await opened).token });
    },
  );
  return releaseCheck;
}

async function dictate(
  $: EngineInterface,
  voiceKey: VoiceKey,
): Promise<string> {
  voiceKey.phase = "recording";
  voiceKey.quickRepeats = 0;
  const opened = $.process.open({ argv: DICTATION_COMMAND });
  const releaseCheck = watchForRelease($, voiceKey, opened);
  try {
    const { token } = await opened;
    const draft = withoutHeldSpaces(await $.prompt.read());
    await $.prompt.fill({ ...draft, mode: "replace" });
    const spoken = await writeWhileSpeaking(
      $,
      token,
      draft.text.slice(0, draft.cursor),
    );
    await $.process.close({ token });
    return draft.text.trim() === "" ? spoken.trim() : "";
  } catch (failure) {
    $.ui.toast(`Dictation failed: ${String(failure)}`);
    return "";
  } finally {
    releaseCheck.cancel();
    voiceKey.phase = "idle";
  }
}

async function submitToRunningOrNextTurn(
  $: EngineInterface,
  spoken: string,
): Promise<void> {
  const enteredRunningTurn = await $.prompt.submit({
    text: spoken,
    asUser: true,
    wait: false,
  });
  if (enteredRunningTurn.drop === undefined) return;
  const enteredNextTurn = await $.prompt.submit({
    text: spoken,
    asUser: true,
    wait: true,
  });
  if (enteredNextTurn.drop !== undefined) throw new Error(enteredNextTurn.drop);
}

async function sendSpoken($: EngineInterface, spoken: string): Promise<void> {
  await $.prompt.fill({ text: "", cursor: 0, mode: "replace" });
  try {
    await submitToRunningOrNextTurn($, spoken);
  } catch (failure) {
    $.ui.toast(`Dictation not sent: ${String(failure)}`);
    await $.prompt.fill({ text: spoken, mode: "insert" });
  }
}

async function dictateAndSend(
  $: EngineInterface,
  voiceKey: VoiceKey,
): Promise<void> {
  const spoken = await dictate($, voiceKey);
  const box = await $.prompt.read();
  if (spoken !== "" && box.text.trim() === spoken) await sendSpoken($, spoken);
}

function forgetQuickRepeats(voiceKey: VoiceKey): void {
  voiceKey.quickRepeats = 0;
  voiceKey.lastPressedAt = 0;
}

function notePress(voiceKey: VoiceKey): boolean {
  const now = Date.now();
  const isQuickRepeat =
    now - voiceKey.lastPressedAt <= LONGEST_KEY_REPEAT_GAP_MILLISECONDS;
  voiceKey.lastPressedAt = now;
  voiceKey.quietChecks = 0;
  return isQuickRepeat;
}

function belongsToHeldKey(voiceKey: VoiceKey, isQuickRepeat: boolean): boolean {
  if (voiceKey.phase === "recording") return true;
  return voiceKey.phase === "transcribing" && isQuickRepeat;
}

function becomesHeld(voiceKey: VoiceKey, isQuickRepeat: boolean): boolean {
  if (voiceKey.phase !== "idle") return false;
  voiceKey.quickRepeats = isQuickRepeat ? voiceKey.quickRepeats + 1 : 0;
  return voiceKey.quickRepeats >= REPEATS_THAT_MEAN_HOLDING;
}

function noteEdit(voiceKey: VoiceKey, inputText: string): void {
  if (/^ +$/.test(inputText)) voiceKey.quietChecks = 0;
  else forgetQuickRepeats(voiceKey);
}

function withoutFoldedRepeats(voiceKey: VoiceKey, inputText: string): string {
  return voiceKey.phase === "idle"
    ? inputText
    : inputText.replace(REPEATS_FOLDED_INTO_ONE_EDIT, "");
}

function takesPress($: EngineInterface, voiceKey: VoiceKey): boolean {
  const isQuickRepeat = notePress(voiceKey);
  if (belongsToHeldKey(voiceKey, isQuickRepeat)) return true;
  if (!becomesHeld(voiceKey, isQuickRepeat)) return false;
  void dictateAndSend($, voiceKey);
  return true;
}

export const register: Register = (on) => {
  const voiceKey: VoiceKey = {
    phase: "idle",
    lastPressedAt: 0,
    quickRepeats: 0,
    quietChecks: 0,
  };

  on("prompt.edit", async (_$, e, next) => {
    noteEdit(voiceKey, e.inputText);
    const inputText = withoutFoldedRepeats(voiceKey, e.inputText);
    const heldOnlyRepeats = inputText === "" && e.inputText !== "";
    return heldOnlyRepeats
      ? { text: e.text, cursor: e.cursor }
      : next({ ...e, inputText });
  });

  on(
    "ui.key",
    { component: "Prompt", action: "voice:pushToTalk" },
    async ($, e, next) => {
      return takesPress($, voiceKey) ? {} : next(e);
    },
  );
};
