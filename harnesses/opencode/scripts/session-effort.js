import { readFileSync, unlinkSync } from "node:fs";
import { homedir } from "node:os";
import path from "node:path";

const REQUESTS = path.join(
  homedir(),
  ".local/state/agent-session/opencode-effort",
);
const DEFAULT_VARIANT = "default";

function requestedEffort(request) {
  try {
    return readFileSync(request, "utf8").trim();
  } catch (error) {
    if (error.code === "ENOENT") return undefined;
    throw error;
  }
}

export function applyRequestedEffort(ui, session) {
  const request = path.join(REQUESTS, session);
  const level = requestedEffort(request);
  if (!level) return;
  ui.model.variant.set(level === DEFAULT_VARIANT ? undefined : level);
  if ((ui.model.current()?.variant ?? DEFAULT_VARIANT) === level)
    unlinkSync(request);
}
