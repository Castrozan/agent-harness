import { createElement, effect, insert, setProp } from "@opentui/solid";
import {
  declineLevel,
  rememberCall,
} from "../../../session-decline/decline-level.mjs";

const HEX_COLORS = {
  green: "#98bb6c",
  cyan: "#7fb4ca",
  yellow: "#e6c384",
  red: "#e46876",
};

function contextTokens(messages) {
  const tokens = messages.findLast(
    (message) => message.type === "assistant" && message.tokens?.output > 0,
  )?.tokens;
  if (!tokens) return 0;
  return (
    tokens.input +
    tokens.output +
    tokens.reasoning +
    tokens.cache.read +
    tokens.cache.write
  );
}

function readKeys(message) {
  if (message.type !== "assistant") return [];
  return message.content
    .filter((part) => part.type === "tool")
    .map((part) => (part.name === "read" ? JSON.stringify(part.state.input) : ""));
}

function sessionHistory(messages) {
  let compactions = 0;
  let recentCalls = [];
  for (const message of messages) {
    if (message.type === "compaction" && message.status === "completed") {
      compactions += 1;
      recentCalls = [];
    }
    recentCalls = readKeys(message).reduce(rememberCall, recentCalls);
  }
  return { compactions, recentCalls };
}

function sessionLevel(context, sessionID) {
  if (!sessionID) return undefined;
  const messages = context.data.session.message.list(sessionID) ?? [];
  return declineLevel({ ...sessionHistory(messages), tokens: contextTokens(messages) });
}

export default {
  id: "dotfiles.opencode.session-decline",
  setup(context) {
    context.ui.slot({
      append: "prompt.footer",
      render(input) {
        const text = createElement("text");
        setProp(text, "wrapMode", "none");
        setProp(text, "flexShrink", 0);
        insert(text, () => sessionLevel(context, input.sessionID)?.text ?? "");
        effect(() =>
          setProp(
            text,
            "fg",
            HEX_COLORS[
              sessionLevel(context, input.sessionID)?.color ?? "green"
            ],
          ),
        );
        return text;
      },
    });
  },
};
