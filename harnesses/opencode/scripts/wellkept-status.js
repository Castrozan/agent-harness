import { createElement, insert, setProp } from "@opentui/solid";
import { createEffect, createSignal, onCleanup } from "solid-js";
import { savedCompactions } from "../../../../tools/wellkept/src/saved-conversation.mjs";
import { sessionStatus } from "../../../../tools/wellkept/src/session-level.mjs";

const CHECK_EVERY_MILLISECONDS = 5000;
const STYLES = {
  green: { fg: "#98bb6c" },
  cyan: { fg: "#7fb4ca" },
  yellow: { fg: "#e6c384" },
  red: { fg: "#e46876" },
  "dark blue": { fg: "#ffffff", bg: "#000087" },
};

function segment(status, position) {
  const text = createElement("text");
  setProp(text, "wrapMode", "none");
  setProp(text, "flexShrink", 0);
  insert(text, () => status()[position]?.text ?? "");
  createEffect(() => {
    const { fg, bg } = STYLES[status()[position]?.color ?? "green"];
    setProp(text, "fg", fg);
    setProp(text, "bg", bg ?? "transparent");
  });
  return text;
}

export default {
  id: "dotfiles.opencode.wellkept-status",
  setup(context) {
    context.ui.slot({
      append: "prompt.footer",
      render(input) {
        const read = () => (input.sessionID ? sessionStatus(input.sessionID, savedCompactions(input.sessionID)) : []);
        const [status, setStatus] = createSignal(read());
        const timer = setInterval(() => setStatus(read()), CHECK_EVERY_MILLISECONDS);
        onCleanup(() => clearInterval(timer));
        return [segment(status, 0), segment(status, 1)];
      },
    });
  },
};
