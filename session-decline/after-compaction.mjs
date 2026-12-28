import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { declineLevel } from "./decline-level.mjs";
import { scanTranscript } from "./transcript-scan.mjs";

const WORDS_BUDGET = 6500;
const LONGEST_MESSAGE = 700;

function shortened(message) {
  if (message.length <= LONGEST_MESSAGE) return message;
  return `${message.slice(0, LONGEST_MESSAGE)} [cut]`;
}

function takeWithin(messages, budget) {
  let used = 0;
  const end = messages.findIndex((message) => (used += message.length + 3) > budget);
  return end === -1 ? messages : messages.slice(0, end);
}

function openingAndLatest(messages) {
  const whole = takeWithin(messages, WORDS_BUDGET);
  if (whole.length === messages.length) return messages.map((message) => `- ${message}`);
  const opening = takeWithin(messages, WORDS_BUDGET / 2);
  const latest = takeWithin(messages.slice(opening.length).reverse(), WORDS_BUDGET / 2).reverse();
  const missing = messages.length - opening.length - latest.length;
  return [
    ...opening.map((message) => `- ${message}`),
    `[${missing} messages left out here]`,
    ...latest.map((message) => `- ${message}`),
  ];
}

function saveWords(sessionId, userWords) {
  const stateRoot = process.env.XDG_STATE_HOME || path.join(os.homedir(), ".local/state");
  const file = path.join(stateRoot, "agent-session-words", `${sessionId}.md`);
  fs.mkdirSync(path.dirname(file), { recursive: true, mode: 0o700 });
  fs.writeFileSync(file, userWords.map((message) => `- ${message}\n`).join("\n"), { mode: 0o600 });
  return file;
}

function restoredWords(userWords, file) {
  return [
    `What the user wrote in this session, oldest first, copied from the transcript. It outranks the summary, a later
message outranks an earlier one, and what they dropped stays dropped. Every message in full, to name as required reading
in any handoff you write: ${file}`,
    ...openingAndLatest(userWords.map(shortened)),
  ].join("\n");
}

function handoffOrder(compactions) {
  return `This session was compacted ${compactions} times and now loses more than it keeps. The user wants work that remains moved
to a fresh session without being asked. Finish the step in hand and wait for your own jobs and agents. If nothing is
left then, or the user is waiting for an answer here, stay and launch nothing. Otherwise write a handoff under
~/.local/state/handoffs/ with the goal, decisions, exact values, what exists and what is left, checked against the files
and not recalled. Start it with \`agent-session launch\`, tell the user where the work went, and stop.`;
}

const { session_id: sessionId, transcript_path: transcriptPath, may_hand_off: mayHandOff } = JSON.parse(
  fs.readFileSync(0, "utf8"),
);
const { compactions: compactionsWritten, userWords } = scanTranscript("claude", transcriptPath);
const compactions = compactionsWritten + 1;
if (userWords.length) {
  const file = saveWords(sessionId, userWords);
  const isDumb = declineLevel({ compactions })?.name === "dumb";
  process.stdout.write(
    [restoredWords(userWords, file), mayHandOff && isDumb && handoffOrder(compactions)]
      .filter(Boolean)
      .join("\n\n"),
  );
}
