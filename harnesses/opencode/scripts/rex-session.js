import { createHash } from "node:crypto";
import { writeFileSync } from "node:fs";

export default {
  id: "dotfiles.opencode.rex-session",
  setup(api) {
    const token = process.env.OSC7577_TOKEN;
    if (
      process.env.OPENCODE_REX_AUTORESTORE !== "1" ||
      !process.env.REX_BLOCK ||
      !token
    )
      return;

    let reportedSession;
    const synchronize = () => {
      const route = api.ui.router.current();
      const session =
        route.type === "session" && /^ses_[A-Za-z0-9]+$/.test(route.sessionID)
          ? route.sessionID
          : null;
      if (session === reportedSession) return;

      const argumentsField =
        session === null
          ? "clear=1"
          : `argv=${["opencode", "--session", session].map((argument) => Buffer.from(argument).toString("base64")).join(",")}`;
      const body = `pid=${process.pid}:time=${Math.floor(Date.now() / 1000)}:${argumentsField}`;
      const digest = createHash("sha256")
        .update(`${body}:${token}`)
        .digest("hex");
      try {
        writeFileSync("/dev/tty", `\x1b]7577;${body}:mac=${digest}\x1b\\`, {
          flag: "w",
        });
        reportedSession = session;
      } catch {
        clearInterval(observer);
      }
    };
    const observer = setInterval(synchronize, 250);
    synchronize();
    return () => clearInterval(observer);
  },
};
