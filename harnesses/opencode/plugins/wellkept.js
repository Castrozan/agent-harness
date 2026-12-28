import { wellkeptForOpenCode } from "../../../../tools/wellkept/adapters/opencode.mjs";

const isInPane = process.env.REX_BLOCK || process.env.HERDR_PANE_ID;

export default wellkeptForOpenCode({ launchCommand: isInPane && "agent-session launch --harness opencode" });
