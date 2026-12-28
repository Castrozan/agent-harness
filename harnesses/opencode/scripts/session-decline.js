import { createElement, effect, insert, setProp } from "@opentui/solid";
import { createEffect, createMemo, createSignal } from "solid-js";
import {
  declineLevel,
  rememberCall,
} from "../../../../tools/wellkept/src/decline-level.mjs";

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

function callsSinceCompaction(messages) {
  const lastCompaction = messages.findLastIndex((message) => message.type === "compaction");
  return messages.slice(lastCompaction + 1).flatMap(readKeys).reduce(rememberCall, []);
}

function trackCompactions(context, sessionID, messages) {
  const [compactions, setCompactions] = createSignal(0);
  const latest = createMemo(() => messages().findLast((message) => message.type === "compaction"));
  createEffect(async () => {
    const id = sessionID();
    if (!id || latest()?.status === "running") return;
    const page = await context.client.message.list({ sessionID: id, type: "compaction", limit: 200 });
    if (id !== sessionID()) return;
    setCompactions(page.data.filter((message) => message.status === "completed").length);
  });
  return compactions;
}

function trackLevel(context, sessionID) {
  const messages = () => (sessionID() && context.data.session.message.list(sessionID())) || [];
  const compactions = trackCompactions(context, sessionID, messages);
  return createMemo(() =>
    declineLevel({
      compactions: compactions(),
      recentCalls: callsSinceCompaction(messages()),
      tokens: contextTokens(messages()),
    }),
  );
}

export default {
  id: "dotfiles.opencode.session-decline",
  setup(context) {
    context.ui.slot({
      append: "prompt.footer",
      render(input) {
        const level = trackLevel(context, () => input.sessionID);
        const text = createElement("text");
        setProp(text, "wrapMode", "none");
        setProp(text, "flexShrink", 0);
        insert(text, () => level()?.text ?? "");
        effect(() => setProp(text, "fg", HEX_COLORS[level()?.color ?? "green"]));
        return text;
      },
    });
  },
};
