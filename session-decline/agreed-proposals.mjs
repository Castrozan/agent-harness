import { openingAndLatest, withoutMiddle } from "./shortened-text.mjs";
import { scanTranscript } from "./transcript-scan.mjs";

const PROPOSALS_BUDGET = 30_000;
const LONGEST_PROPOSAL = 1600;
const SHORT_ANSWER = 120;

const { exchanges } = scanTranscript("claude", process.argv[2]);
const answered = exchanges
  .filter(({ words, reply }) => reply && words.length <= SHORT_ANSWER)
  .map(({ words, reply }) => `You: ${withoutMiddle(reply, LONGEST_PROPOSAL)}\nUser: ${words}\n`);

if (answered.length) {
  process.stdout.write(
    [
      `Replies of yours that the user answered briefly, oldest first, copied from the transcript. What they accepted is decided
and binds like their own words. What they refused or passed over was only your proposal. A later answer outranks an
earlier one.
`,
      ...openingAndLatest(answered, PROPOSALS_BUDGET),
    ].join("\n"),
  );
}
