import {
  declineLevel,
  rememberCall,
} from "../../../session-decline/decline-level.mjs";

const THEME_COLORS = {
  green: "success",
  cyan: "accent",
  yellow: "warning",
  red: "error",
};

function readKeys(entry) {
  if (entry.type !== "message" || entry.message?.role !== "assistant")
    return [];
  return entry.message.content
    .filter((block) => block.type === "toolCall")
    .map((block) =>
      block.name === "read" ? JSON.stringify(block.arguments) : "",
    );
}

function sessionHistory(entries) {
  let compactions = 0;
  let recentCalls = [];
  for (const entry of entries) {
    if (entry.type === "compaction") {
      compactions += 1;
      recentCalls = [];
    }
    for (const readKey of readKeys(entry))
      recentCalls = rememberCall(recentCalls, readKey);
  }
  return { compactions, recentCalls };
}

function showDecline(_event, context) {
  if (!context.hasUI) return;
  const tokens = context.getContextUsage()?.tokens ?? 0;
  const history = sessionHistory(context.sessionManager.getBranch());
  const level = declineLevel({ ...history, tokens });
  const text =
    tokens || history.compactions
      ? context.ui.theme.fg(THEME_COLORS[level.color], level.text)
      : undefined;
  context.ui.setStatus("session-decline", text);
}

export default function sessionDecline(pi) {
  for (const event of ["session_start", "turn_end", "session_compact"])
    pi.on(event, showDecline);
}
