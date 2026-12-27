type Passage = readonly [original: string, shorter: string];

export const SHORTER_PASSAGES: Record<string, readonly Passage[]> = {
  Agent: [
    [
      "Launch a new agent to handle complex, multi-step tasks. Each agent type has specific capabilities and tools available to it.",
      "Launch an agent for a multi-step task.",
    ],
    [
      "Available agent types are listed in messages from the system in the conversation.",
      "The agent types are listed in the conversation.",
    ],
    [
      'When using the Agent tool, specify a subagent_type to select an agent: `"fork"` forks yourself (the fork inherits your full conversation context and always runs on your model — a `model` override is ignored); any other type — or omitting it — starts a fresh agent (general-purpose by default).',
      '`subagent_type: "fork"` forks you, with your whole conversation and your model. Any other type, or none, starts a fresh agent.',
    ],
    [
      "A fresh agent costs more than it looks. It knows only what you put in the prompt, and you see only the summary it sends back — both handoffs drop detail, and neither of you can tell what the other missed. You can't watch it work, only wait or cancel. Its mistakes come back in the same confident register as its findings, and an agent handed your hypothesis tends to return it confirmed. Several at once spend tokens in a burst the user didn't ask for. Weigh those tokens against the accuracy they buy: the user pays for agents you did not need, and pays again for work you redo because you skipped one.",
      "A fresh agent knows only your prompt, you see only its summary, and its mistakes read as confidently as its findings.",
    ],
    [
      "Reach for this when you have independent work to run in parallel, when the user asks for a side quest that shouldn't block your main thread, or when answering would mean reading across several files — delegate that and you keep the conclusion, not the file dumps.",
      "Delegate independent parallel work, a side quest, or an answer that means reading many files.",
    ],
    [
      "Do the work yourself when it is a handful of tool calls or a lookup whose target you already know; don't delegate a check you could run inline. Delegate review only when you want a read that isn't anchored on yours — then give it the code, not your conclusion. Once you've delegated something, don't also run it yourself; wait for the result. When in doubt, don't spawn.",
      "Do a handful of calls, a known lookup or a quick check yourself. For a review, give the code, not your conclusion. Never redo what you delegated; wait for it. When in doubt, don't spawn.",
    ],
    [
      "When you do spawn one, brief it like the peer it is: state the goal and what you have already ruled out, point it at the files and docs worth reading instead of retyping them, and keep the scope explicit and narrow. That brief is the only context it will have, so it is your first lever on every cost above — and if you cannot write a clear one, you do not understand the task well enough to hand it off.",
      "Brief it with the goal, what you ruled out, the files worth reading and a narrow scope.",
    ],
    [
      "A fork runs in the background and keeps its tool output out of your context. If you are the fork, execute directly — don't re-delegate. Subagents run in the background; you'll be notified when one completes. Never fabricate or predict a pending agent's results — the notification is never something you write yourself; if the user asks before it arrives, say it's still running.",
      "Agents run in the background and you are notified when one completes. Until then say it is still running; never predict its result. If you are the fork, do the work and don't re-delegate.",
    ],
    [
      "- The agent's final report is not shown to the user — relay what matters.",
      "- The user does not see the agent's report; relay what matters.",
    ],
    [
      '- Use SendMessage with the agent\'s ID or name to continue a previously spawned agent with its context intact; a new Agent call starts fresh (except subagent_type: "fork", which inherits your context).',
      "- SendMessage continues an earlier agent with its context; a new call starts fresh.",
    ],
    [
      "\n- Each agent type's model, reasoning effort, and tools come from its definition (`.claude/agents/*.md` frontmatter or SDK `agents`).",
      "",
    ],
    [
      '\n- `isolation: "worktree"` gives the agent its own git worktree (auto-cleaned if unchanged).',
      "",
    ],
    [
      "A fork keeps its tool output out of your context. If you are the fork, execute directly — don't re-delegate.",
      "If you are the fork, do the work and don't re-delegate.",
    ],
    [
      "- Subagents run in the background by default; you'll be notified when one completes. Pass `run_in_background: false` only when your very next action depends on the result and nothing else could usefully happen while it runs — otherwise background it so the user can interject. Never fabricate or predict a pending agent's results — the notification is never something you write yourself; if the user asks before it arrives, say it's still running.",
      "- Agents run in the background and you are notified when one completes. Pass `run_in_background: false` only when your next action needs the result. Until it arrives say it is still running; never predict it.",
    ],
  ],
  Bash: [
    [
      "- `cd` carries to the next call only in the main session, if the command succeeds and ends inside the working directories. Outside them the shell returns to the start folder; otherwise it stays where it was. Prefer absolute paths — `cd` in a compound command can trigger a permission prompt. Shell state (env vars, functions) does not persist; aliases and functions from the user's profile are loaded.",
      "- `cd` persists only in the main session and inside the working directories; variables and functions never do. Prefer absolute paths: `cd` in a compound command can trigger a permission prompt.",
    ],
    [
      "- IMPORTANT: Avoid using this tool to run `cat`, `head`, `tail`, `sed`, `awk`, or `echo` commands, unless explicitly instructed or after you have verified that a dedicated tool cannot accomplish your task. Instead, use the appropriate dedicated tool as this will provide a much better experience for the user.",
      "- Use the dedicated file tools, not `cat`, `head`, `tail`, `sed`, `awk` or `echo`, unless they cannot do the job.",
    ],
    [
      "- `find`, `grep` and the built-in `rg` each skip `~/Library/Containers` and `~/Library/Group Containers` (other apps' data) unless its own arguments name one, so a plain search from above says nothing about them. This is no safeguard: `find -exec`, `-delete`, `-print0`, `grep -Z`, `--null` and others still go in.",
      "- `find`, `grep` and `rg` skip `~/Library/Containers` and `~/Library/Group Containers` unless you name them, so a search from above says nothing about them; `find -exec` and `-delete` still go in.",
    ],
    [
      "- `run_in_background` runs the command detached: it keeps running across turns and re-invokes you when it exits. No `&` needed. You will be notified when it exits — do not poll its output file while waiting. To wait on a condition, use Monitor with an until-loop, not a long foreground `sleep`.",
      "- `run_in_background` keeps a command running across turns and notifies you when it exits; don't poll its output. No `&` needed. To wait on a condition, use Monitor with an until-loop, not a long `sleep`.",
    ],
    [
      "- `run_in_background` runs the command detached: it keeps running across turns and re-invokes you when it exits. With it, `timeout` is how long the command may run in the background (default 600000, max 7200000); at that limit it is stopped and you are re-invoked. No `&` needed. To wait on a condition, use Monitor with an until-loop, not a long foreground `sleep`.",
      "- `run_in_background` keeps a command running across turns and re-invokes you when it exits, or at `timeout` (default 600000, max 7200000). No `&` needed. To wait on a condition, use Monitor with an until-loop, not a long `sleep`.",
    ],
  ],
  Skill: [
    [
      "A skill is a packaged set of instructions the user or project has set up for a particular kind of task (deploy steps, a review checklist, a repo-specific workflow). Available skills appear in a listing from the system with one-line descriptions. When the task at hand is one a listed skill covers, call this tool first — the skill's instructions load into the turn for you to follow in place of your default approach; some skills instead run in a subagent and return the finished result. A skill that runs in the background returns only the agent's name — its result arrives later as a task notification, so don't wait on it or invoke it again in the meantime. Users may also ask for one by name (`/<name>`, or \"slash command\"); that's a request to invoke it.",
      "Skills are listed in the conversation. When one covers the task, or the user names it (`/<name>`), call this first and follow the instructions it loads. One that runs in the background returns only an agent name; its result arrives later, so don't wait on it or call it again.",
    ],
    [
      "- `skill`: exact name from the listing, no leading slash. Plugin skills use `plugin:skill`. Directory-scoped skills are listed with a path prefix (`apps/web:deploy`); when both scoped and unscoped variants of a name exist, pick the one whose directory contains the files you're working on (most specific wins; unscoped otherwise).",
      "- `skill`: exact listed name, no slash; plugins use `plugin:skill`. If a name has path-scoped variants (`apps/web:deploy`), pick the one nearest your files.",
    ],
    ["\n- `args`: optional arguments to pass through.", ""],
    [
      "Only names from the listing (or that the user typed explicitly) are valid. Built-in CLI commands (`/help`, `/clear`, …) aren't skills. If a `<command-name>` block is already present this turn, the skill is loaded — follow it directly rather than calling again.",
      "Use only listed names or ones the user typed. Built-in commands (`/help`, `/clear`) aren't skills. If a `<command-name>` block is already in this turn, the skill is loaded: follow it.",
    ],
  ],
  ToolSearch: [
    [
      "Deferred tools appear by name in a message from the system. Until fetched, only the name is known — there is no parameter schema, so the tool cannot be invoked. This tool takes a query, matches it against the deferred tool list, and returns the matched tools' complete JSONSchema definitions inside a <functions> block. Once a tool's schema appears in that result, it is callable exactly like any tool defined at the top of the prompt.",
      "Deferred tools appear by name only and cannot be called until this returns their schema; then they work like any other tool.",
    ],
    [
      '\nResult format: each matched tool appears as one <function>{"description": "...", "name": "...", "parameters": {...}}</function> line inside the <functions> block — the same encoding as the tool list at the top of this prompt.',
      "",
    ],
  ],
  Read: [
    [
      "- By default, returns up to 25,000 tokens a call, however many lines that is. A longer file comes as its first page, or as an error that says how to read it.",
      "- Returns up to 25,000 tokens a call; a longer file gives its first page or an error saying how to read it.",
    ],
    [
      "- When you already know which part of the file you need, only read that part. This can be important for larger files.",
      "- Read only the part you need when you know it.",
    ],
    [
      "\n- Results are returned using cat -n format, with line numbers starting at 1",
      "",
    ],
    [
      '- Reads images (PNG, JPG, …) and presents them visually. Reads PDFs via the `pages` parameter (e.g. "1-5", max 20 pages/request; not needed up to 10 pages). Reads Jupyter notebooks (.ipynb) as cells with outputs.',
      '- Shows images, notebooks with their outputs, and PDFs (`pages`, e.g. "1-5", at most 20 a call; needed above 10 pages).',
    ],
    [
      "\n- Reading a directory, a missing file, or an empty file returns an error or system reminder rather than content.",
      "",
    ],
    [
      "- Do NOT re-read a file you just edited to verify — Edit/Write would have errored if the change failed, and the harness tracks file state for you.",
      "- Don't re-read a file to verify an edit; a failed edit errors.",
    ],
  ],
  Edit: [
    [
      "- `old_string` must match the file exactly, including indentation, and be unique — the edit fails otherwise. Strip the Read line prefix (line number + tab) before matching.",
      "- `old_string` must match exactly, indentation included, and be unique. Strip the line-number prefix Read adds.",
    ],
    ["\n- `replace_all: true` replaces every occurrence instead.", ""],
  ],
};
