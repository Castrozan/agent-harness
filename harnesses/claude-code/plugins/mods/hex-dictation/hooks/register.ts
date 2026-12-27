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

async function sendWhatHexHeard($: EngineInterface) {
  const text = await hexDictation($, "stop", "--print");
  if (text === "") return;
  const draft = (await $.prompt.read()).text.trim();
  if (draft === "") {
    await $.prompt.fill({ text: "", cursor: 0, mode: "replace" });
    const sent = await $.prompt.submit({ text, asUser: true, wait: false });
    if (sent.drop === undefined) return;
  }
  await $.prompt.fill({ text, mode: "insert" });
}

let release: Timer | undefined;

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
    if (!/^ +$/.test(e.inputText)) return next(e);
    const now = Date.now();
    const isRepeat = now - lastSpaceAt <= LONGEST_KEY_REPEAT_GAP_MILLISECONDS;
    quickRepeats = isRepeat ? quickRepeats + e.inputText.length : 0;
    lastSpaceAt = now;
    if (!release && quickRepeats < REPEATS_THAT_MEAN_HOLDING) return next(e);
    if (!release) void hexDictation($, "start");
    recordUntilQuiet($);
    return { text: e.text, cursor: e.cursor };
  });
};
