import type { Child, EngineInterface } from "claude-code";

type Heard = { text: string; final: boolean } | { failure: string };
type Draft = { text: string; cursor: number };
type LiveText = { before: string; written: string };

const withSpacing = (
  before: string,
  transcript: string,
  after: string,
): string =>
  transcript &&
  `${/\S$/.test(before) ? " " : ""}${transcript}${/^\S/.test(after) ? " " : ""}`;

export const withoutHeldSpaces = (draft: Draft): Draft => {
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

export async function writeWhileSpeaking(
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
