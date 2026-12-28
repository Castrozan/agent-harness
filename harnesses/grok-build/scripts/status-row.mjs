import fs from "node:fs";
import { countCompactions } from "../../../../tools/wellkept/src/read-transcript.mjs";
import { painted, sessionStatus } from "../../../../tools/wellkept/src/session-level.mjs";

const ANSI = { cyan: 36, magenta: 35, dim: 2 };
const paint = (color, text) => `\u001b[${ANSI[color]}m${text}\u001b[0m`;

const input = JSON.parse(fs.readFileSync(0, "utf8"));
const model = [input.model?.display_name, input.effort?.level].filter(Boolean).join(" ");
const used = input.context_window?.used_percentage;

const row = [
  input.workspace?.branch && paint("magenta", input.workspace.branch),
  model && paint("cyan", model),
  used !== undefined && `${paint("dim", "ctx")} ${used}%`,
  ...(input.session_id
    ? sessionStatus(input.session_id, countCompactions("grok", input.session_id, input)).map(painted)
    : []),
  input.session_id && paint("dim", input.session_id),
];

process.stdout.write(row.filter(Boolean).join(paint("dim", " | ")));
