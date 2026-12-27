import type { Register } from "claude-code";
import { SHORTER_PASSAGES } from "./shorter-passages";

const TOOLS_LOADED_ON_REQUEST = [
  "ListAgents",
  "ScheduleWakeup",
  "Workflow",
  "mcp__claude_ai_Claude_Docs__batch",
  "mcp__claude_ai_Claude_Docs__guide",
  "mcp__claude_ai_Claude_Docs__update",
];

const CLAUDE_DOCS_INSTRUCTIONS =
  /## claude\.ai Claude Docs\n[\s\S]*?(?=\n## |$)/;
const CLAUDE_DOCS_POINTER = `## claude.ai Claude Docs
For a claude.ai document or artifact link, or when the user asks for a doc, first call the \`guide\` tool of Claude Docs with \`["topic.instructions"]\`.
`;

const WEB_FETCH_AGENT_LINE = /^- web-fetch: .*$/m;
const WEB_FETCH_AGENT_SUMMARY =
  "- web-fetch: Reads public web pages: give it the full URLs and the question, and it returns the answer. Use it when a page settles the question, then send follow-ups with SendMessage. It fails on private or signed-in pages; do not retry a site that refuses it. (Tools: WebFetch)";

export const register: Register = (on) => {
  for (const tool of TOOLS_LOADED_ON_REQUEST) {
    on("tool.describe", { tool }, async (_engine, description, next) => ({
      ...(await next(description)),
      isDeferred: true,
    }));
  }

  for (const [tool, passages] of Object.entries(SHORTER_PASSAGES)) {
    on("tool.describe", { tool }, async (_engine, description, next) => {
      const answer = await next(description);
      return {
        ...answer,
        description: passages.reduce(
          (text, [original, shorter]) => text.replace(original, () => shorter),
          answer.description,
        ),
      };
    });
  }

  on(
    "prompt.attachment",
    { type: "mcp_instructions_delta" },
    async (_engine, attachment, next) =>
      next({
        ...attachment,
        text: attachment.text.replace(
          CLAUDE_DOCS_INSTRUCTIONS,
          () => CLAUDE_DOCS_POINTER,
        ),
      }),
  );

  on(
    "prompt.attachment",
    { type: "agent_listing_delta" },
    async (_engine, attachment, next) =>
      next({
        ...attachment,
        text: attachment.text.replace(
          WEB_FETCH_AGENT_LINE,
          () => WEB_FETCH_AGENT_SUMMARY,
        ),
      }),
  );
};
