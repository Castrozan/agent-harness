import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import readline from "node:readline";
import { declineLevel } from "./decline-level.mjs";
import { scanTranscript } from "./transcript-scan.mjs";

const URI = "ui://session-decline/footer";
const STATE_KEY = "com.openai/codex-statusline-state";
const TOOL = {
  name: "statusline",
  title: "Session decline",
  description: "Draws the Codex footer. Not for the model to call.",
  inputSchema: { type: "object", properties: {} },
  _meta: { "openai/ui": { entrypoints: [{ type: "statusline", resourceUri: URI }] } },
};
const rolloutPaths = new Map();

function rolloutPath(threadId) {
  const known = rolloutPaths.get(threadId);
  if (known) return known;
  const sessions = path.join(process.env.CODEX_HOME || path.join(os.homedir(), ".codex"), "sessions");
  const found = fs
    .readdirSync(sessions, { recursive: true })
    .find((entry) => entry.endsWith(`${threadId}.jsonl`));
  if (!found) return undefined;
  rolloutPaths.set(threadId, path.join(sessions, found));
  return rolloutPaths.get(threadId);
}

function gitBranch(directory) {
  for (let current = directory; ; current = path.dirname(current)) {
    const marker = path.join(current, ".git");
    if (fs.existsSync(marker)) {
      const gitDirectory = fs.statSync(marker).isDirectory()
        ? marker
        : path.resolve(current, fs.readFileSync(marker, "utf8").replace("gitdir:", "").trim());
      const head = fs.readFileSync(path.join(gitDirectory, "HEAD"), "utf8").trim();
      return head.replace(/^ref: refs\/heads\//, "").slice(0, 40);
    }
    if (current === path.dirname(current)) return undefined;
  }
}

function weeklyLimit(account) {
  const windows = (account?.rate_limits ?? []).flatMap((limit) => [
    limit.primary_limit,
    limit.secondary_limit,
  ]);
  const weekly = windows.find((window) => window?.window_minutes === 10080);
  return weekly && `weekly ${Math.round(weekly.used_percent)}%`;
}

function footer(state) {
  const thread = state.thread ?? {};
  const context = thread.usage?.context ?? {};
  const transcript = thread.id && rolloutPath(thread.id);
  const history = transcript ? scanTranscript("codex", transcript) : {};
  const tokens = context.used_tokens ?? 0;
  const level = declineLevel({ ...history, tokens });
  const branch = thread.workspace?.cwd && gitBranch(thread.workspace.cwd);
  const model = [thread.model?.display_name, thread.model?.reasoning_effort].filter(Boolean).join(" ");
  const fields = [
    [branch, "status-branch"],
    [model, "status-model"],
    [context.used_percentage !== undefined && `ctx ${Math.round(context.used_percentage)}%`, "status-usage"],
    [(tokens > 0 || history.compactions > 0) && level.text, level.color],
    [weeklyLimit(state.account), "status-limit"],
    [thread.name, "status-thread"],
    [thread.id, "status-metadata"],
  ];
  return {
    type: "row",
    props: { gap: 2, rowGap: 0, wrap: "wrap" },
    children: fields
      .filter(([text]) => text)
      .map(([text, color]) => ({ type: "text", props: { color }, children: [text] })),
  };
}

function respond(method, params) {
  switch (method) {
    case "initialize":
      return {
        protocolVersion: "2025-06-18",
        capabilities: { tools: {}, resources: {} },
        serverInfo: { name: "session-decline", version: "1.0" },
      };
    case "ping":
      return {};
    case "tools/list":
      return { tools: [TOOL] };
    case "tools/call":
      return { content: [{ type: "text", text: `The status line is ${URI}.` }] };
    case "resources/list":
      return { resources: [{ name: "footer", uri: URI, mimeType: "application/json" }] };
    case "resources/templates/list":
      return { resourceTemplates: [] };
    case "resources/read":
      return {
        contents: [
          {
            uri: URI,
            mimeType: "application/json",
            text: JSON.stringify(footer(params._meta?.[STATE_KEY] ?? {})),
          },
        ],
      };
    default:
      throw new Error(`Method not found: ${method}`);
  }
}

for await (const line of readline.createInterface({ input: process.stdin })) {
  const request = JSON.parse(line);
  if (request.id === undefined) continue;
  let reply;
  try {
    reply = { result: respond(request.method, request.params ?? {}) };
  } catch (error) {
    reply = { error: { code: -32603, message: error.message } };
  }
  process.stdout.write(`${JSON.stringify({ jsonrpc: "2.0", id: request.id, ...reply })}\n`);
}
