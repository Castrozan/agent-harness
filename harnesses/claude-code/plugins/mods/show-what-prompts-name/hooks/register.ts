import type { EngineInterface, Register } from "claude-code";

const LOOKUP_TIMEOUT_MILLISECONDS = 2_000;
const LONGEST_FAILURE_CHARACTERS = 500;
const READ_FOR_THE_AGENT =
  "The Read tool ran on this file just now, so Edit accepts it without another Read. Its result for";
const READ_FOR_A_SUBAGENT = "The content just now of";

type Named = { read: string[]; described: string[] };

async function lookUp($: EngineInterface, prompt: string): Promise<Named> {
  const script = `${$.plugin.root}/lookup/look_up_prompt.py`;
  const { exitCode, stdout, stderr } = await $.process.run(
    ["python3", script, await $.session.cwd()],
    { stdin: prompt, timeoutMs: LOOKUP_TIMEOUT_MILLISECONDS },
  );
  if (exitCode === 0) return JSON.parse(stdout);
  const failure = `${script} failed: ${stderr.slice(-LONGEST_FAILURE_CHARACTERS)}`;
  return { read: [], described: stderr ? [failure] : [] };
}

async function readFile(
  $: EngineInterface,
  path: string,
  claim: string,
): Promise<string[]> {
  const answer = await $.tool.call({ tool: "Read", file_path: path });
  return "text" in answer && answer.text
    ? [`${claim} ${path}:\n${answer.text}`]
    : [];
}

async function showWhatIsNamed(
  $: EngineInterface,
  prompt: string,
  claim: string,
): Promise<string[]> {
  const { read, described } = await lookUp($, prompt);
  const contents = await Promise.all(
    read.map((path) => readFile($, path, claim).catch(() => [])),
  );
  const found = described.length
    ? [
        `What this prompt names, looked up just now:\n\n${described.join("\n\n")}`,
      ]
    : [];
  return [...contents.flat(), ...found];
}

export const register: Register = (on) => {
  on("prompt.submit", async ($, prompt, next) => {
    if (prompt.command || prompt.isMeta) return next(prompt);
    const shown = await showWhatIsNamed($, prompt.text, READ_FOR_THE_AGENT);
    if (!shown.length) return next(prompt);
    return next({ ...prompt, context: [...(prompt.context ?? []), ...shown] });
  }).catch((_engine, prompt, next) => next(prompt));

  on("agent.spawn", async ($, agent, next) => {
    if (agent.subagentType === "fork") return next(agent);
    const shown = await showWhatIsNamed($, agent.prompt, READ_FOR_A_SUBAGENT);
    if (!shown.length) return next(agent);
    return next({ ...agent, prompt: [agent.prompt, ...shown].join("\n\n") });
  }).catch((_engine, agent, next) => next(agent));
};
