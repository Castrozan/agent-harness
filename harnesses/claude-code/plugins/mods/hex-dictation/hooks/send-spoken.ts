import type { EngineInterface } from "claude-code";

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

export async function sendSpoken($: EngineInterface, spoken: string): Promise<void> {
  await $.prompt.fill({ text: "", cursor: 0, mode: "replace" });
  try {
    await submitToRunningOrNextTurn($, spoken);
  } catch (failure) {
    $.ui.toast(`Dictation not sent: ${String(failure)}`);
    await $.prompt.fill({ text: spoken, mode: "insert" });
  }
}
