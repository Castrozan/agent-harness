const LONGEST_KEY_REPEAT_GAP_MILLISECONDS = 150;
const REPEATS_FOLDED_INTO_ONE_EDIT = /^ {2,}/;
const REPEATS_THAT_MEAN_HOLDING = 2;

export type VoiceKey = {
  phase: "idle" | "recording" | "transcribing";
  lastPressedAt: number;
  quickRepeats: number;
  quietChecks: number;
};

function forgetQuickRepeats(voiceKey: VoiceKey): void {
  voiceKey.quickRepeats = 0;
  voiceKey.lastPressedAt = 0;
}

export function notePress(voiceKey: VoiceKey): boolean {
  const now = Date.now();
  const isQuickRepeat =
    now - voiceKey.lastPressedAt <= LONGEST_KEY_REPEAT_GAP_MILLISECONDS;
  voiceKey.lastPressedAt = now;
  voiceKey.quietChecks = 0;
  return isQuickRepeat;
}

export function belongsToHeldKey(voiceKey: VoiceKey, isQuickRepeat: boolean): boolean {
  if (voiceKey.phase === "recording") return true;
  return voiceKey.phase === "transcribing" && isQuickRepeat;
}

export function becomesHeld(voiceKey: VoiceKey, isQuickRepeat: boolean): boolean {
  if (voiceKey.phase !== "idle") return false;
  voiceKey.quickRepeats = isQuickRepeat ? voiceKey.quickRepeats + 1 : 0;
  return voiceKey.quickRepeats >= REPEATS_THAT_MEAN_HOLDING;
}

export function noteEdit(voiceKey: VoiceKey, inputText: string): void {
  if (/^ +$/.test(inputText)) voiceKey.quietChecks = 0;
  else forgetQuickRepeats(voiceKey);
}

export function withoutFoldedRepeats(voiceKey: VoiceKey, inputText: string): string {
  return voiceKey.phase === "idle"
    ? inputText
    : inputText.replace(REPEATS_FOLDED_INTO_ONE_EDIT, "");
}
