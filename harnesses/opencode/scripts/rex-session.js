import { createHash } from "node:crypto";
import { writeFileSync } from "node:fs";

import { applyRequestedEffort } from "./session-effort.js";

function activeSession(route) {
  if (route.type === "session" && /^ses_[A-Za-z0-9]+$/.test(route.sessionID))
    return route.sessionID;
  return null;
}

function writeResumeClaim(token, session) {
  const argumentsField =
    session === null
      ? "clear=1"
      : `argv=${["opencode", "--session", session].map((argument) => Buffer.from(argument).toString("base64")).join(",")}`;
  const body = `pid=${process.pid}:time=${Math.floor(Date.now() / 1000)}:${argumentsField}`;
  const digest = createHash("sha256").update(`${body}:${token}`).digest("hex");
  writeFileSync("/dev/tty", `\x1b]7577;${body}:mac=${digest}\x1b\\`, {
    flag: "w",
  });
}

function observeSession(router, token) {
  let reportedSession;
  const synchronize = () => {
    const session = activeSession(router.current());
    if (session === reportedSession) return;

    try {
      writeResumeClaim(token, session);
      reportedSession = session;
    } catch {
      clearInterval(observer);
    }
  };
  const observer = setInterval(synchronize, 250);
  synchronize();
  return () => clearInterval(observer);
}

function observeEffortRequests(api) {
  let applying = false;
  const observer = setInterval(async () => {
    const session = activeSession(api.ui.router.current());
    if (!session || applying) return;
    applying = true;
    try {
      await applyRequestedEffort(api, session);
    } catch {
    } finally {
      applying = false;
    }
  }, 250);
  return () => clearInterval(observer);
}

export default {
  id: "dotfiles.opencode.rex-session",
  setup(api) {
    const stopEffortRequests = observeEffortRequests(api);
    const token = process.env.OPENCODE_REX_RESUME_CREDENTIAL;
    if (
      process.env.OPENCODE_REX_AUTORESTORE !== "1" ||
      !process.env.REX_BLOCK ||
      !token
    )
      return stopEffortRequests;

    const stopSession = observeSession(api.ui.router, token);
    return () => {
      stopEffortRequests();
      stopSession();
    };
  },
};
