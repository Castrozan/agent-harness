import type { EngineInterface, Register, Timer } from "claude-code";
import { withoutHeldSpaces, writeWhileSpeaking } from "./live-text";
import { sendSpoken } from "./send-spoken";
import {
  becomesHeld,
  belongsToHeldKey,
  noteEdit,
  notePress,
  type VoiceKey,
  withoutFoldedRepeats,
} from "./voice-key";

const DICTATION_COMMAND = ["@python@", "@liveDictation@", "@recorder@"];
const RELEASE_CHECK_INTERVAL_MILLISECONDS = 50;
const QUIET_CHECKS_THAT_MEAN_RELEASED = 12;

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

async function dictateAndSend(
  $: EngineInterface,
  voiceKey: VoiceKey,
): Promise<void> {
  const spoken = await dictate($, voiceKey);
  const box = await $.prompt.read();
  if (spoken !== "" && box.text.trim() === spoken) await sendSpoken($, spoken);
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
