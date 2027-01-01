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

export async function applyRequestedEffort({ client, ui }, sessionID) {
  const request = path.join(REQUESTS, sessionID);
  const variant = requestedEffort(request);
  const model = ui.model.current();
  if (!variant || !model) return;
  if ((model.variant ?? DEFAULT_VARIANT) === variant) {
    unlinkSync(request);
    return;
  }
  await client.session.switchModel({
    sessionID,
    model: { providerID: model.providerID, id: model.modelID, variant },
  });
}
