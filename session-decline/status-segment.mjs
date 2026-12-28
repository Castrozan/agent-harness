import fs from "node:fs";
import { declineLevel } from "./decline-level.mjs";
import { scanTranscript } from "./transcript-scan.mjs";

const ANSI = { green: 32, yellow: 33, red: 31, cyan: 36, magenta: 35, dim: 2 };
const paint = (color, text) => `\u001b[${ANSI[color]}m${text}\u001b[0m`;

function declineSegment(harness, transcriptPath, tokens) {
  const history =
    transcriptPath && fs.existsSync(transcriptPath) ? scanTranscript(harness, transcriptPath) : {};
  if (!tokens && !history.compactions) return "";
  const level = declineLevel({ ...history, tokens: tokens ?? 0 });
  return paint(level.color, level.text);
}

function claudeSegment(input) {
  return declineSegment("claude", input.transcript_path, input.context_window?.total_input_tokens);
}

function grokRow(input) {
  const context = input.context_window ?? {};
  const model = [input.model?.display_name, input.effort?.level].filter(Boolean).join(" ");
  return [
    input.workspace?.branch && paint("magenta", input.workspace.branch),
    model && paint("cyan", model),
    context.used_percentage !== undefined && `${paint("dim", "ctx")} ${context.used_percentage}%`,
    declineSegment("grok", input.transcript_path, context.context_tokens),
    input.session_id && paint("dim", input.session_id),
  ]
    .filter(Boolean)
    .join(paint("dim", " | "));
}

const RENDERERS = { claude: claudeSegment, grok: grokRow };

process.stdout.write(RENDERERS[process.argv[2]](JSON.parse(fs.readFileSync(0, "utf8"))));
