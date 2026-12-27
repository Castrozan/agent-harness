import type { EngineInterface, Register, Timer } from "claude-code";

const LONGEST_KEY_REPEAT_GAP_MILLISECONDS = 150;
const REPEATS_THAT_MEAN_HOLDING = 2;
const QUIET_THAT_MEANS_RELEASED_MILLISECONDS = 600;
const LONGEST_WAIT_FOR_PASTE_MILLISECONDS = 15000;

async function hexDictation(
  $: EngineInterface,
  action: "start" | "stop",
): Promise<void> {
  const hex = await $.process.run(["@hex@", "dictation", action]);
  if (hex.exitCode !== 0) $.ui.toast(hex.stderr || `Hex could not ${action}`);
}

async function send($: EngineInterface, text: string): Promise<void> {
  const sent = await $.prompt.submit({ text, asUser: true, wait: false });
  if (sent.drop !== undefined) await $.prompt.fill({ text, mode: "insert" });
}

export const register: Register = (on) => {
  let lastSpaceAt = 0;
  let quickRepeats = 0;
  let pasteExpectedUntil = 0;
  let release: Timer | undefined;

  on("prompt.edit", async ($, e, next) => {
    const now = Date.now();
    if (/^ +$/.test(e.inputText)) {
      const isRepeat = now - lastSpaceAt <= LONGEST_KEY_REPEAT_GAP_MILLISECONDS;
      quickRepeats = isRepeat ? quickRepeats + e.inputText.length : 0;
      lastSpaceAt = now;
      if (!release && quickRepeats < REPEATS_THAT_MEAN_HOLDING) return next(e);
      if (!release) void hexDictation($, "start");
      release?.cancel();
      release = $.clock.after(QUIET_THAT_MEANS_RELEASED_MILLISECONDS, () => {
        release = undefined;
        pasteExpectedUntil = Date.now() + LONGEST_WAIT_FOR_PASTE_MILLISECONDS;
        void hexDictation($, "stop");
      });
      return { text: e.text, cursor: e.cursor };
    }
    const isHexPaste = e.key === undefined && now < pasteExpectedUntil;
    if (!isHexPaste || e.inputText.trim() === "") return next(e);
    pasteExpectedUntil = 0;
    if (e.text.trim() !== "") return next(e);
    void send($, e.inputText.trim());
    return { text: "", cursor: 0 };
  });
};
