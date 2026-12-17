const FOREGROUND_WAIT_CEILING_MILLISECONDS = 5000;

export function capForegroundShellWait(event) {
  if (event.tool !== "shell" || event.codemode === true) return;
  if (event.input === null || typeof event.input !== "object") return;
  if (event.input.background === true) return;
  const requestedTimeout = event.input.timeout;
  if (
    requestedTimeout > 0 &&
    requestedTimeout <= FOREGROUND_WAIT_CEILING_MILLISECONDS
  )
    return;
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
