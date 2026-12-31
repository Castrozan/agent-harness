import { wellkeptForPi } from "../../../../tools/wellkept/adapters/pi.mjs";

const isInPane = process.env.REX_BLOCK;

export default wellkeptForPi({ launchCommand: isInPane && "agent-session launch --harness pi" });
