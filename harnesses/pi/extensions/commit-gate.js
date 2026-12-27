import { spawn } from "node:child_process";

const hookRunnerPath = "@hookRunnerPath@";
const hookTimeoutMilliseconds = 15000;
const gatedToolNames = { bash: "Bash", edit: "Edit", write: "Write" };

function runGate(payload) {
  return new Promise((resolve, reject) => {
    const gate = spawn(
      hookRunnerPath,
      ["commit-gate-dispatcher", "--surface=pi"],
      { stdio: ["pipe", "pipe", "ignore"], timeout: hookTimeoutMilliseconds },
    );
    let output = "";
    gate.stdout.setEncoding("utf8");
    gate.stdout.on("data", (chunk) => (output += chunk));
    gate.on("error", reject);
    gate.on("close", () => {
      try {
        resolve(output.trim() ? JSON.parse(output) : {});
      } catch (failure) {
        reject(failure);
      }
    });
    gate.stdin.on("error", () => {});
    gate.stdin.end(JSON.stringify(payload));
  });
}

function toolPayload(eventName, event, context) {
  return {
    hook_event_name: eventName,
    session_id: context.sessionManager.getSessionId(),
    tool_use_id: event.toolCallId,
    tool_name: gatedToolNames[event.toolName],
    tool_input: event.input,
    cwd: context.cwd,
  };
}

async function gateDecision(payload) {
  try {
    return await runGate(payload);
  } catch (failure) {
    console.error(`Commit gate skipped: ${failure.message}`);
    return {};
  }
}

export default function commitGate(pi) {
  let askedToCommit = false;

  pi.on("tool_call", async (event, context) => {
    if (!gatedToolNames[event.toolName]) return;
    const output = await gateDecision(
      toolPayload("PreToolUse", event, context),
    );
    const decision = output.hookSpecificOutput;
    if (decision?.permissionDecision !== "deny") return;
    return { block: true, reason: decision.permissionDecisionReason };
  });

  pi.on("tool_result", async (event, context) => {
    if (!gatedToolNames[event.toolName]) return;
    const output = await gateDecision(
      toolPayload("PostToolUse", event, context),
    );
    const notice = output.hookSpecificOutput?.additionalContext;
    if (!notice) return;
    return { content: [...event.content, { type: "text", text: notice }] };
  });

  pi.on("agent_settled", async (_event, context) => {
    const output = await gateDecision({
      hook_event_name: "Stop",
      session_id: context.sessionManager.getSessionId(),
      stop_hook_active: askedToCommit,
      cwd: context.cwd,
    });
    askedToCommit = output.decision === "block";
    if (!askedToCommit) return;
    pi.sendMessage(
      { customType: "commit-gate", content: output.reason, display: true },
      { triggerTurn: true, deliverAs: "followUp" },
    );
  });
}
