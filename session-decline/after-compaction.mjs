import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { declineLevel } from "./decline-level.mjs";
import { openingAndLatest, withoutMiddle } from "./shortened-text.mjs";
import { scanTranscript } from "./transcript-scan.mjs";

const WORDS_BUDGET = 6500;
const LONGEST_MESSAGE = 700;

function saveExchanges(sessionId, exchanges) {
  const stateRoot = process.env.XDG_STATE_HOME || path.join(os.homedir(), ".local/state");
  const file = path.join(stateRoot, "agent-session-words", `${sessionId}.md`);
  const text = exchanges
    .map(({ words, reply }) => (reply ? `## Agent\n\n${reply}\n\n` : "") + `## User\n\n${words}\n`)
    .join("\n");
  fs.mkdirSync(path.dirname(file), { recursive: true, mode: 0o700 });
  fs.writeFileSync(file, text, { mode: 0o600 });
  return file;
}

function restoredWords(exchanges, file) {
  const messages = exchanges.map(({ words }) => `- ${withoutMiddle(words, LONGEST_MESSAGE)}`);
  return [
    `What the user wrote in this session, oldest first, copied from the transcript. It outranks the summary, a later
message outranks an earlier one, and what they dropped stays dropped. This file holds every message in full, each after
the reply of yours it answered: ${file}
Search it before you reopen a decision, propose something again or say you do not know. Name it as required reading in
any handoff you write.`,
    ...openingAndLatest(messages, WORDS_BUDGET),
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
const { compactions: compactionsWritten, exchanges } = scanTranscript("claude", transcriptPath);
const compactions = compactionsWritten + 1;
if (exchanges.length) {
  const file = saveExchanges(sessionId, exchanges);
  const isDumb = declineLevel({ compactions })?.name === "dumb";
  process.stdout.write(
    [restoredWords(exchanges, file), mayHandOff && isDumb && handoffOrder(compactions)]
      .filter(Boolean)
      .join("\n\n"),
  );
}
