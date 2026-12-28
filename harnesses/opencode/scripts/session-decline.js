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

function sessionHistory(messages) {
  let compactions = 0;
  let recentCalls = [];
  for (const message of messages) {
    if (message.type === "compaction" && message.status === "completed") {
      compactions += 1;
      recentCalls = [];
    }
    if (message.type !== "assistant") continue;
    for (const part of message.content.filter(
      (content) => content.type === "tool",
    )) {
      const readKey =
        part.name === "read" ? JSON.stringify(part.state.input) : "";
      recentCalls = rememberCall(recentCalls, readKey);
    }
  }
  return { compactions, recentCalls };
}

function sessionLevel(context, sessionID) {
  const messages = sessionID
    ? (context.data.session.message.list(sessionID) ?? [])
    : [];
  const tokens = contextTokens(messages);
  const history = sessionHistory(messages);
  return tokens || history.compactions
    ? declineLevel({ ...history, tokens })
    : undefined;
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
