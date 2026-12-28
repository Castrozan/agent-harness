import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { rememberCall } from "./decline-level.mjs";

const CHUNK_BYTES = 16 * 1024 * 1024;
const NEWLINE = 10;
const EMPTY_STATE = { offset: 0, compactions: 0, recentCalls: [] };

function claudeEvents(line) {
  const isCompaction = line.includes('"subtype":"compact_boundary"');
  if (!isCompaction && !line.includes('"type":"tool_use"')) return [];
  const record = JSON.parse(line);
  if (record.isSidechain) return [];
  if (record.type === "system" && record.subtype === "compact_boundary") return [{ compaction: true }];
  if (record.type !== "assistant") return [];
  return (record.message?.content ?? [])
    .filter((block) => block.type === "tool_use")
    .map((block) => ({ readKey: block.name === "Read" ? JSON.stringify(block.input) : "" }));
}

function codexEvents(line) {
  if (!line.includes('"type":"compacted"')) return [];
  return JSON.parse(line).type === "compacted" ? [{ compaction: true }] : [];
}

function grokEvents(line) {
  const isCompaction = line.includes('"sessionUpdate":"compaction_checkpoint"');
  if (!isCompaction && !line.includes('"sessionUpdate":"tool_call"')) return [];
  const update = JSON.parse(line).params?.update;
  if (update?.sessionUpdate === "compaction_checkpoint") return [{ compaction: true }];
  if (update?.sessionUpdate !== "tool_call") return [];
  return [{ readKey: update.kind === "read" ? JSON.stringify(update.rawInput) : "" }];
}

const EVENT_READERS = { claude: claudeEvents, codex: codexEvents, grok: grokEvents };

function applyEvent(state, event) {
  if (event.compaction) return { ...state, compactions: state.compactions + 1, recentCalls: [] };
  return { ...state, recentCalls: rememberCall(state.recentCalls, event.readKey) };
}

function statePath(transcriptPath) {
  const cacheRoot = process.env.XDG_CACHE_HOME || path.join(os.homedir(), ".cache");
  const name = transcriptPath.replaceAll(/[^A-Za-z0-9.-]/g, "_").slice(-200);
  return path.join(cacheRoot, "agent-session-decline", `${name}.json`);
}

function loadState(file) {
  try {
    return JSON.parse(fs.readFileSync(file, "utf8"));
  } catch {
    return EMPTY_STATE;
  }
}

function saveState(file, state) {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  const temporary = `${file}.${process.pid}`;
  fs.writeFileSync(temporary, JSON.stringify(state));
  fs.renameSync(temporary, file);
}

export function scanTranscript(harness, transcriptPath) {
  const readEvents = EVENT_READERS[harness];
  const cacheFile = statePath(transcriptPath);
  const size = fs.statSync(transcriptPath).size;
  let state = loadState(cacheFile);
  if (state.offset > size) state = EMPTY_STATE;
  const descriptor = fs.openSync(transcriptPath, "r");
  try {
    let chunkBytes = CHUNK_BYTES;
    while (state.offset < size) {
      const chunk = Buffer.alloc(Math.min(chunkBytes, size - state.offset));
      const bytesRead = fs.readSync(descriptor, chunk, 0, chunk.length, state.offset);
      const lastNewline = chunk.subarray(0, bytesRead).lastIndexOf(NEWLINE);
      if (lastNewline < 0) {
        if (state.offset + bytesRead >= size) break;
        chunkBytes *= 2;
        continue;
      }
      for (const line of chunk.toString("utf8", 0, lastNewline).split("\n")) {
        for (const event of readEvents(line)) state = applyEvent(state, event);
      }
      state = { ...state, offset: state.offset + lastNewline + 1 };
      saveState(cacheFile, state);
    }
  } finally {
    fs.closeSync(descriptor);
  }
  return state;
}
