const FOREGROUND_WAIT_CEILING_MILLISECONDS = 5000;

function isDirectShellCall(event) {
  return event.tool === "shell" && event.codemode !== true;
}

function runsInForeground(input) {
  return (
    typeof input === "object" && input !== null && input.background !== true
  );
}

function waitsWithinCeiling(requestedTimeout) {
  return (
    requestedTimeout > 0 &&
    requestedTimeout <= FOREGROUND_WAIT_CEILING_MILLISECONDS
  );
}

export function capForegroundShellWait(event) {
  if (!isDirectShellCall(event) || !runsInForeground(event.input)) return;
  if (waitsWithinCeiling(event.input.timeout)) return;
  event.input.timeout = FOREGROUND_WAIT_CEILING_MILLISECONDS;
}

export default {
  id: "dotfiles.foreground-shell-auto-background",
  async setup(context) {
    await context.tool.hook("execute.before", async (event) => {
      capForegroundShellWait(event);
    });
  },
};
