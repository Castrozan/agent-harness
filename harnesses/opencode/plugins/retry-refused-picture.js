const RETRY_DELAYS_IN_MILLISECONDS = [5000, 20000, 80000];
const FIRST_RETRY_ATTEMPT = 2;

export default {
  id: "dotfiles.retry-refused-picture",
  async setup(context) {
    await context.session.hook("retry", async (event) => {
      if (!event.error.message.includes("[422102]")) return;
      const delay =
        RETRY_DELAYS_IN_MILLISECONDS[event.attempt - FIRST_RETRY_ATTEMPT];
      if (delay !== undefined) event.decision = { retry: true, delay };
    });
  },
};
