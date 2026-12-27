import type { EngineInterface, Register, Timer } from "claude-code";

const HEX_DICTATION = "@hexDictation@".split(" ");
const HEX_HEARD_NO_SPEECH = 4;
const LONGEST_TRANSCRIPTION_MILLISECONDS = 75000;
const LONGEST_KEY_REPEAT_GAP_MILLISECONDS = 150;
const REPEATS_THAT_MEAN_HOLDING = 2;
const QUIET_THAT_MEANS_RELEASED_MILLISECONDS = 600;

async function hexDictation($: EngineInterface, ...action: string[]) {
  const hex = await $.process.run([...HEX_DICTATION, ...action], {
    timeoutMs: LONGEST_TRANSCRIPTION_MILLISECONDS,
  });
  if (hex.exitCode !== 0 && hex.exitCode !== HEX_HEARD_NO_SPEECH)
    $.ui.toast(hex.stderr || `Hex could not ${action[0]} dictating`);
  return hex.exitCode === 0 ? hex.stdout.trim() : "";
}

type Draft = { text: string; cursor: number };

let release: Timer | undefined;
let caretWhenPressed = 0;

function withoutHeldSpaces({ text, cursor }: Draft): Draft {
  if (!/^ +$/.test(text.slice(caretWhenPressed, cursor)))
    return { text, cursor };
  return {
    text: text.slice(0, caretWhenPressed) + text.slice(cursor),
    cursor: caretWhenPressed,
  };
}

async function clearHeldSpaces($: EngineInterface) {
  const box = await $.prompt.read();
  const draft = withoutHeldSpaces(box);
  if (draft.text !== box.text)
    await $.prompt.fill({ ...draft, mode: "replace" });
}

async function sendWhatHexHeard($: EngineInterface) {
  const heard = hexDictation($, "stop", "--print");
  await clearHeldSpaces($);
  const text = await heard;
  if (text === "") return;
  const draft = await $.prompt.read();
  if (draft.text.trim() === "") {
    await $.prompt.fill({ text: "", cursor: 0, mode: "replace" });
    const sent = await $.prompt.submit({ text, asUser: true, wait: false });
    if (sent.drop === undefined) return;
  }
  const before = /\S$/.test(draft.text.slice(0, draft.cursor)) ? " " : "";
  const after = /^\S/.test(draft.text.slice(draft.cursor)) ? " " : "";
  await $.prompt.fill({ text: before + text + after, mode: "insert" });
}

function recordUntilQuiet($: EngineInterface) {
  release?.cancel();
  release = $.clock.after(QUIET_THAT_MEANS_RELEASED_MILLISECONDS, () => {
    release = undefined;
    void sendWhatHexHeard($);
  });
}

export const register: Register = (on) => {
  let lastSpaceAt = 0;
  let quickRepeats = 0;

  on("ui.key", { component: "Prompt", key: "space" }, async ($, e, next) => {
    if (!release) return next(e);
    recordUntilQuiet($);
    return {};
  });

  on("prompt.edit", async ($, e, next) => {
    if (!/^ +$/.test(e.inputText)) {
      lastSpaceAt = 0;
      return next(e);
    }
    const now = Date.now();
    const gap = now - lastSpaceAt;
    lastSpaceAt = now;
    if (!release && gap > QUIET_THAT_MEANS_RELEASED_MILLISECONDS)
      caretWhenPressed = e.cursor;
    const repeatsFoldedIntoThisEdit = e.inputText.length - 1;
    quickRepeats =
      gap <= LONGEST_KEY_REPEAT_GAP_MILLISECONDS
        ? quickRepeats + 1 + repeatsFoldedIntoThisEdit
        : repeatsFoldedIntoThisEdit;
    if (!release && quickRepeats < REPEATS_THAT_MEAN_HOLDING) return next(e);
    if (!release) void hexDictation($, "start");
    recordUntilQuiet($);
    return withoutHeldSpaces(e);
  });
};
