import { wellkeptForOpenCode } from "../../../../tools/wellkept/adapters/opencode.mjs";

const isInPane = process.env.REX_BLOCK;

export default wellkeptForOpenCode({ launchCommand: isInPane && "agent-session launch --harness opencode" });
