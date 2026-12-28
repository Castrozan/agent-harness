import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { rememberCall } from "./decline-level.mjs";
import { claudeReply, claudeUserWords } from "./claude-user-words.mjs";

const CHUNK_BYTES = 16 * 1024 * 1024;
const NEWLINE = 10;
const EMPTY_STATE = { offset: 0, compactions: 0, recentCalls: [], lastReply: "", exchanges: [] };

function claudeEvents(line) {
  const isCompaction = line.includes('"subtype":"compact_boundary"');
  const mayHoldUserWords = line.includes('"origin"') || line.includes("<command-args>");
  if (!isCompaction && !mayHoldUserWords && !line.includes('"type":"assistant"')) return [];
  const record = JSON.parse(line);
  if (record.isSidechain) return [];
  const userWords = mayHoldUserWords && claudeUserWords(record);
  if (userWords) return [{ userWords }];
  if (record.type === "system" && record.subtype === "compact_boundary") return [{ compaction: true }];
  if (record.type !== "assistant") return [];
  const reply = claudeReply(record);
  const calls = (record.message?.content ?? [])
    .filter((block) => block.type === "tool_use")
    .map((block) => ({ readKey: block.name === "Read" ? JSON.stringify(block.input) : "" }));
  return reply ? [{ reply }, ...calls] : calls;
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
  if (event.reply) return { ...state, lastReply: event.reply };
  if (event.userWords) {
    const exchange = { words: event.userWords, reply: state.lastReply };
    return { ...state, lastReply: "", exchanges: [...state.exchanges, exchange] };
  }
  return { ...state, recentCalls: rememberCall(state.recentCalls, event.readKey) };
}

function statePath(transcriptPath) {
  const cacheRoot = process.env.XDG_CACHE_HOME || path.join(os.homedir(), ".cache");
  const name = transcriptPath.replaceAll(/[^A-Za-z0-9.-]/g, "_").slice(-200);
  return path.join(cacheRoot, "agent-session-decline", `${name}.json`);
}

function loadState(file) {
  try {
    const state = JSON.parse(fs.readFileSync(file, "utf8"));
    return state.exchanges ? state : EMPTY_STATE;
  } catch {
    return EMPTY_STATE;
  }
}

function saveState(file, state) {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  const temporary = `${file}.${process.pid}`;
  fs.writeFileSync(temporary, JSON.stringify(state), { mode: 0o600 });
  fs.renameSync(temporary, file);
}

function* completeLineBlocks(descriptor, start, end) {
  let offset = start;
  let chunkBytes = CHUNK_BYTES;
  while (offset < end) {
    const chunk = Buffer.alloc(Math.min(chunkBytes, end - offset));
    const bytesRead = fs.readSync(descriptor, chunk, 0, chunk.length, offset);
    const blockBytes = chunk.subarray(0, bytesRead).lastIndexOf(NEWLINE) + 1;
    if (blockBytes === 0 && offset + bytesRead >= end) return;
    if (blockBytes === 0) {
      chunkBytes *= 2;
      continue;
    }
    offset += blockBytes;
    yield { lines: chunk.toString("utf8", 0, blockBytes - 1).split("\n"), offset };
  }
}

export function scanTranscript(harness, transcriptPath) {
  const cacheFile = statePath(transcriptPath);
  const size = fs.statSync(transcriptPath).size;
  const saved = loadState(cacheFile);
  let state = saved.offset > size ? EMPTY_STATE : saved;
  const descriptor = fs.openSync(transcriptPath, "r");
  try {
    for (const block of completeLineBlocks(descriptor, state.offset, size)) {
      state = block.lines.flatMap(EVENT_READERS[harness]).reduce(applyEvent, state);
      state = { ...state, offset: block.offset };
      saveState(cacheFile, state);
    }
  } finally {
    fs.closeSync(descriptor);
  }
  return state;
}
