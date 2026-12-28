import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const wellkept = fileURLToPath(new URL("../../../../tools/wellkept/bin/wellkept.mjs", import.meta.url));
const isInPane = process.env.REX_BLOCK || process.env.HERDR_PANE_ID;
const launch = isInPane ? ["--launch", "agent-session launch --harness grok"] : [];
const { status } = spawnSync(
  process.execPath,
  [wellkept, "hold", "--harness", "grok", "--budget", "3800", ...launch],
  { stdio: "inherit" },
);
process.exit(status ?? 1);
