import type { EngineInterface } from "claude-code";

async function returnToPrompt(
  $: EngineInterface,
  spoken: string,
  reason: string,
): Promise<void> {
  await $.prompt.fill({ text: spoken, mode: "insert" });
  $.ui.toast(`Press Enter to send your dictation: ${reason}`);
}

export async function sendSpoken(
  $: EngineInterface,
  spoken: string,
): Promise<void> {
  await $.prompt.fill({ text: "", cursor: 0, mode: "replace" });
  try {
    const sent = await $.prompt.submit({
      text: spoken,
      asUser: true,
      wait: false,
    });
    if (sent.drop !== undefined) await returnToPrompt($, spoken, sent.drop);
  } catch (failure) {
    await returnToPrompt($, spoken, String(failure));
  }
}
