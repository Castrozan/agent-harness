import { createElement, insert, setProp } from "@opentui/solid";
import { createSignal, onCleanup } from "solid-js";
import { restoreFailed } from "../../../../tools/wellkept/src/unfinished-restore.mjs";

const CHECK_EVERY_MILLISECONDS = 5000;
const RED = "#e46876";

export default {
  id: "dotfiles.opencode.wellkept-failure",
  setup(context) {
    context.ui.slot({
      append: "prompt.footer",
      render(input) {
        const [failed, setFailed] = createSignal(false);
        const check = () => setFailed(Boolean(input.sessionID) && restoreFailed(input.sessionID));
        const timer = setInterval(check, CHECK_EVERY_MILLISECONDS);
        onCleanup(() => clearInterval(timer));
        check();
        const text = createElement("text");
        setProp(text, "wrapMode", "none");
        setProp(text, "flexShrink", 0);
        setProp(text, "fg", RED);
        insert(text, () => (failed() ? "wellkept: not restored" : ""));
        return text;
      },
    });
  },
};
