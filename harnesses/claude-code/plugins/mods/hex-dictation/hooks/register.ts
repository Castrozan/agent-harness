import type { Child, EngineInterface, Register, Timer } from "claude-code";

const HEX_DICTATION = "@hexDictation@".split(" ");
const START_WHILE_SPACE_HELD = "@startWhileSpaceHeld@";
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
let isFollowingPress = false;
let pressesFollowed = 0;
let isHeld = false;
let starter: Promise<Child> | undefined;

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

function keepStarterReady($: EngineInterface): Promise<Child> {
  starter ??= $.process
    .open({ argv: [START_WHILE_SPACE_HELD] })
    .then(({ token }) => token);
  return starter;
}

async function followPress($: EngineInterface) {
  isFollowingPress = true;
  try {
    const token = await keepStarterReady($);
    const press = `${++pressesFollowed} `;
    let unread = "";
    const nextAnswer = async () => {
      while (true) {
        while (!unread.includes("\n")) {
          const piece = await $.process.read({ token });
          if (!("text" in piece)) throw new Error("The Hex starter stopped");
          unread += piece.text;
        }
        const end = unread.indexOf("\n");
        const line = unread.slice(0, end);
        unread = unread.slice(end + 1);
        if (line.startsWith(press)) return line.slice(press.length);
      }
    };
    await $.process.send({ token, text: `${press.trim()}\n` });
    const answer = await nextAnswer();
    if (answer === "typed") return;
    if (answer !== "held") {
      $.ui.toast(`Hex could not start dictating: ${answer}`);
      return;
    }
    isHeld = true;
    await clearHeldSpaces($);
    await nextAnswer();
    void sendWhatHexHeard($);
  } catch (failure) {
    starter = undefined;
    if (isHeld) void hexDictation($, "cancel");
    $.ui.toast(`Hex could not follow the held Space: ${failure}`);
  } finally {
    isHeld = false;
    isFollowingPress = false;
  }
}

export const register: Register = (on) => {
  on("session.start", async ($, e, next) => {
    if (START_WHILE_SPACE_HELD) keepStarterReady($).catch(() => (starter = undefined));
    return next(e);
  });

  let lastSpaceAt = 0;
  let quickRepeats = 0;

  on("ui.key", { component: "Prompt", key: "space" }, async ($, e, next) => {
    if (isHeld) return {};
    if (!release) return next(e);
    recordUntilQuiet($);
    return {};
  });

  on("prompt.edit", async ($, e, next) => {
    if (!/^ +$/.test(e.inputText)) {
      lastSpaceAt = 0;
      return next(e);
    }
    if (START_WHILE_SPACE_HELD) {
      if (isHeld) return withoutHeldSpaces(e);
      if (!isFollowingPress) {
        caretWhenPressed = e.cursor;
        void followPress($);
      }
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
