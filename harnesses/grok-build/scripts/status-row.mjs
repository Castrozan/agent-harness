import fs from "node:fs";
import { restoreFailed } from "../../../../tools/wellkept/src/unfinished-restore.mjs";

const ANSI = { red: 31, cyan: 36, magenta: 35, dim: 2 };
const paint = (color, text) => `\u001b[${ANSI[color]}m${text}\u001b[0m`;

const input = JSON.parse(fs.readFileSync(0, "utf8"));
const model = [input.model?.display_name, input.effort?.level].filter(Boolean).join(" ");
const used = input.context_window?.used_percentage;

const row = [
  input.workspace?.branch && paint("magenta", input.workspace.branch),
  model && paint("cyan", model),
  used !== undefined && `${paint("dim", "ctx")} ${used}%`,
  input.session_id && restoreFailed(input.session_id) && paint("red", "wellkept: not restored"),
  input.session_id && paint("dim", input.session_id),
];

process.stdout.write(row.filter(Boolean).join(paint("dim", " | ")));
