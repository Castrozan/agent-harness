import { spawn } from "node:child_process";
import { resolve as absolutePath } from "node:path";

const hookTimeoutMilliseconds = 15000;
const watchedTools = {
  bash: "Bash",
  edit: "Edit",
  write: "Write",
  read: "Read",
  grep: "Grep",
  find: "Glob",
};
const editingTools = ["edit", "write"];

function askReplay(event) {
  return new Promise((resolve) => {
    const program = spawn("replay-hook", ["pi"], {
      stdio: ["pipe", "pipe", "pipe"],
      timeout: hookTimeoutMilliseconds,
    });
    let output = "";
    let problem = "";
    program.stdout.setEncoding("utf8");
    program.stderr.setEncoding("utf8");
    program.stdout.on("data", (chunk) => (output += chunk));
    program.stderr.on("data", (chunk) => (problem += chunk));
    program.stdin.on("error", () => {});
    program.on("error", (failure) => resolve(`replay: ${failure.message}`));
    program.on("close", (exitCode) =>
      resolve(
        exitCode === 0
          ? output.trim()
          : problem.trim() || `replay: replay-hook exited with ${exitCode}`,
      ),
    );
    program.stdin.end(JSON.stringify(event));
  });
}

function sessionEvent(name, context, fields = {}) {
  return {
    hook_event_name: name,
    session_id: context.sessionManager.getSessionId(),
    cwd: context.cwd,
    ...fields,
  };
}

function toolEvent(name, event, context) {
  return sessionEvent(name, context, {
    tool_name: watchedTools[event.toolName],
    tool_use_id: event.toolCallId,
    tool_input: event.input,
  });
}

export default function replayForPi(pi) {
  pi.on("before_agent_start", async (event, context) => {
    const isPrompt = event.messageType !== "custom";
    const report = await askReplay(
      sessionEvent("UserPromptSubmit", context, {
        prompt: isPrompt ? event.prompt : "",
      }),
    );
    if (!report) return;
    return {
      message: { customType: "replay", content: report, display: true },
    };
  });

  pi.on("tool_call", async (event, context) => {
    if (!watchedTools[event.toolName]) return;
    const problem = await askReplay(toolEvent("PreToolUse", event, context));
    if (problem) console.error(problem);
  });

  pi.on("tool_result", async (event, context) => {
    if (!watchedTools[event.toolName]) return;
    const changed = editingTools.includes(event.toolName) && event.input.path;
    const notice = await askReplay({
      ...toolEvent("PostToolUse", event, context),
      changed_paths: changed ? absolutePath(context.cwd, event.input.path) : "",
    });
    if (!notice) return;
    return { content: [...event.content, { type: "text", text: notice }] };
  });

  pi.on("agent_settled", async (_event, context) => {
    const problem = await askReplay(sessionEvent("Stop", context));
    if (problem) console.error(problem);
  });
}
