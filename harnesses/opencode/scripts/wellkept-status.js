import { execFile } from "node:child_process";
import { createHash } from "node:crypto";
import { readFile } from "node:fs/promises";
import { homedir } from "node:os";
import path from "node:path";
import { createElement, insert, setProp } from "@opentui/solid";
import { createEffect, createMemo, createSignal, onCleanup } from "solid-js";
import { savedCompactions } from "../../../../tools/wellkept/src/saved-conversation.mjs";
import {
  painted,
  sessionStatus,
} from "../../../../tools/wellkept/src/session-level.mjs";

const RENDERER = path.join(homedir(), ".claude/hooks/run-hook");
const RENDER_TIMEOUT_MILLISECONDS = 10_000;
const REDRAW_EVERY_MILLISECONDS = 5000;
const LIMIT_EVERY_MILLISECONDS = 60_000;
const SPINNER_EVERY_MILLISECONDS = 100;
const SPINNER_FRAMES = [..."⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"];

const GO_PROVIDER = "opencode-go";
const GO_USAGE_URL = "https://opencode.ai/inference/go/v1/usage";
const GO_KEY_FILES = ["opencode-api-key", "opencode-second-account-api-key"];

const COMPACTION_RESERVED_SHARE = 0.15;
const COMPACTION_RESERVED_TOKENS = 16_000;

const MUTED = { fg: "#727169" };
const RED = { fg: "#e46876" };
const STYLES_BY_ANSI_CODE = {
  2: MUTED,
  31: RED,
  32: { fg: "#98bb6c" },
  33: { fg: "#e6c384" },
  34: { fg: "#7e9cd8" },
  35: { fg: "#957fb8" },
  36: { fg: "#7fb4ca" },
  "97;48;5;18": { fg: "#ffffff", bg: "#000087" },
};

function compactionTrigger({ context, input }) {
  const window = input && context ? Math.min(input, context) : input || context;
  if (!window) return undefined;
  const reserved = Math.max(
    Math.floor(window * COMPACTION_RESERVED_SHARE),
    COMPACTION_RESERVED_TOKENS,
  );
  return window >= 2 * COMPACTION_RESERVED_TOKENS ? window - reserved : window;
}

function usedTokens(messages) {
  const compacted = messages.findLastIndex(
    ({ type, status }) => type === "compaction" && status === "completed",
  );
  const last = messages.findLast(
    ({ type, tokens }, index) =>
      type === "assistant" && tokens && index > compacted,
  );
  if (!last) return 0;
  const { input, output, reasoning, cache } = last.tokens;
  return input + output + reasoning + cache.read + cache.write;
}

async function keyOfAccount(credentialId) {
  for (const name of GO_KEY_FILES) {
    const key = await readFile(
      path.join(homedir(), ".secrets", name),
      "utf8",
    ).catch(() => "");
    const fingerprint = createHash("sha256")
      .update(key.trim())
      .digest("hex")
      .slice(0, 12);
    if (credentialId.endsWith(`_${fingerprint}`)) return key.trim();
  }
  return undefined;
}

async function fiveHourLimit(credentialId) {
  const key = await keyOfAccount(credentialId);
  if (!key) return undefined;
  const response = await fetch(GO_USAGE_URL, {
    headers: { Authorization: `Bearer ${key}`, Accept: "application/json" },
    signal: AbortSignal.timeout(RENDER_TIMEOUT_MILLISECONDS),
  });
  if (!response.ok) return undefined;
  const { rolling } = (await response.json()).usage;
  return {
    used_percentage: rolling.percent,
    resets_at: Date.parse(rolling.resetsAt) / 1000,
  };
}

function renderedLine(values) {
  return new Promise((resolve) => {
    const renderer = execFile(
      RENDERER,
      ["claude-status-line"],
      { timeout: RENDER_TIMEOUT_MILLISECONDS },
      (error, output) =>
        resolve(error ? "\u001b[31mstatus line failed" : output),
    );
    renderer.stdin.on("error", () => {});
    renderer.stdin.end(JSON.stringify(values));
  });
}

function styledPieces(line) {
  let style = MUTED;
  return line.split(/\u001b\[([\d;]*)m/).flatMap((piece, position) => {
    if (position % 2) {
      style = STYLES_BY_ANSI_CODE[piece] ?? MUTED;
      return [];
    }
    return piece ? [{ text: piece, style }] : [];
  });
}

function textElement(content, { fg, bg }) {
  const text = createElement("text");
  setProp(text, "wrapMode", "none");
  setProp(text, "flexShrink", 0);
  setProp(text, "fg", fg);
  if (bg) setProp(text, "bg", bg);
  insert(text, content);
  return text;
}

function row(properties, content) {
  const box = createElement("box");
  setProp(box, "flexDirection", "row");
  for (const [name, value] of Object.entries(properties))
    setProp(box, name, value);
  insert(box, content);
  return box;
}

function statusValues(context, sessionID) {
  const { data, ui } = context;
  const session = sessionID && data.session.get(sessionID);
  const location =
    session?.location ?? context.location ?? data.location.default();
  const selected = ui.model.current();
  const model = data.location.model
    .list(location)
    ?.find(
      ({ id, providerID }) =>
        id === selected?.modelID && providerID === selected.providerID,
    );
  const used = usedTokens(
    (sessionID && data.session.message.list(sessionID)) || [],
  );
  const trigger = model && compactionTrigger(model.limit);
  return {
    cwd: location?.directory,
    model: { display_name: model?.name ?? selected?.modelID },
    effort: { level: selected?.variant },
    context_window: {
      used_percentage:
        used && trigger ? Math.min(100, (used * 100) / trigger) : undefined,
    },
    session_id: sessionID && data.session.root(sessionID),
  };
}

function activeGoCredential(context, sessionID) {
  const { data, ui } = context;
  if (ui.model.current()?.providerID !== GO_PROVIDER) return undefined;
  const location =
    (sessionID && data.session.get(sessionID)?.location) ||
    context.location ||
    data.location.default();
  return data.location.integration
    .list(location)
    ?.find(({ id }) => id === GO_PROVIDER)
    ?.connections.find(({ type }) => type === "credential")?.id;
}

function every(milliseconds, action) {
  const timer = setInterval(action, milliseconds);
  onCleanup(() => clearInterval(timer));
}

function statusLine(context, input) {
  const [line, setLine] = createSignal("");
  const [limit, setLimit] = createSignal();
  const values = createMemo(() => statusValues(context, input.sessionID));
  const credential = createMemo(() =>
    activeGoCredential(context, input.sessionID),
  );
  let disposed = false;
  let drawing = false;
  let changedWhileDrawing = false;
  onCleanup(() => {
    disposed = true;
  });

  const draw = async () => {
    if (drawing) {
      changedWhileDrawing = true;
      return;
    }
    drawing = true;
    do {
      changedWhileDrawing = false;
      const { sessionID } = input;
      const level = sessionID
        ? sessionStatus(sessionID, savedCompactions(sessionID))
            .map(painted)
            .join(" ")
        : "";
      const drawn = await renderedLine({
        ...values(),
        session_level: level,
        rate_limits: { five_hour: limit() },
      });
      if (!disposed) setLine(drawn);
    } while (changedWhileDrawing && !disposed);
    drawing = false;
  };

  const readLimit = async () => {
    const asked = credential();
    const read = asked && (await fiveHourLimit(asked).catch(() => undefined));
    if (!disposed && asked === credential()) setLimit(read || undefined);
  };

  createEffect(() => {
    values();
    limit();
    void draw();
  });
  createEffect(() => {
    credential();
    setLimit(undefined);
    void readLimit();
  });
  every(REDRAW_EVERY_MILLISECONDS, draw);
  every(LIMIT_EVERY_MILLISECONDS, readLimit);

  return row({ flexShrink: 1, minWidth: 0, overflow: "hidden" }, () =>
    styledPieces(line()).map(({ text, style }) => textElement(text, style)),
  );
}

function backgroundJobs(context, sessionID) {
  const count = sessionID ? context.data.job.list(sessionID).length : 0;
  return count ? `${count} running` : "";
}

function interruptHint(running, frame) {
  return running ? `${SPINNER_FRAMES[frame]} esc interrupt` : "";
}

function activity(context, input) {
  const [frame, setFrame] = createSignal(0);
  const running = createMemo(() =>
    Boolean(input.sessionID && context.data.session.status(input.sessionID) === "running"),
  );
  createEffect(() => {
    if (running()) every(SPINNER_EVERY_MILLISECONDS, () => setFrame((shown) => (shown + 1) % SPINNER_FRAMES.length));
  });
  const words = () => {
    if (input.mode === "shell") return "esc exit shell mode";
    const shown = [backgroundJobs(context, input.sessionID), interruptHint(running(), frame())];
    return shown.filter(Boolean).join(" · ");
  };
  return textElement(words, MUTED);
}

export default {
  id: "dotfiles.opencode.wellkept-status",
  setup(context) {
    context.ui.slot({
      replace: "prompt.footer",
      render: (input) =>
        row(
          { flexGrow: 1, minWidth: 0, gap: 2, justifyContent: "space-between" },
          [statusLine(context, input), activity(context, input)],
        ),
    });
  },
};
