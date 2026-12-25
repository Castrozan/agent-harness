---
name: application-diagram
---

### Pick the one question

Answer the request with one drawing. For an application's architecture, draw the [building](../assets/building.py): the
parts that run and what passes between them, which is a C4 container view. For "what happens when" or "how does X work",
draw the [timeline](../assets/timeline.py): one lane per actor, time running right, which is a C4 dynamic view. Ask
nothing.

### Draw what runs, not how files are arranged

A part is something with its own job at run time: a process, a service, a page, or, inside a single process, the module
that owns a responsibility. Folders, packages, build files and dependency graphs are not parts. Drawing them is the
usual failure, because a file listing gives them away without reading any code.

Find the parts from what starts: service definitions, main entry points, event and hotkey registrations. Follow the main
path from its outside trigger to its visible result, then add the stored state, the external systems, and the failure a
user would notice.

### Earn every arrow

Open the line that makes each call, write or read before drawing it, and point the arrow from the side that acts. Open
the error handling behind each failure line the same way: a fallback or retry often contradicts what the README says. A
name, a README or a manifest is not evidence.

Remove what you could not find in code, or label it `unverified` when the drawing makes no sense without it. Label each
arrow with a specific verb and what is passed, never "uses" or "calls".

### Draw with the helper

Never type boxes or arrows yourself. The examples and helper sit in this skill's own `assets` and `scripts` directories,
beside its `SKILL.md`, not in the application. Read the matching example, then write a throwaway script in its shape
against [Drawing](../scripts/terminal_drawing.py), sized to the columns `python3 scripts/terminal_width.py` prints.

Run it with `PYTHONPATH` set to the `scripts` directory; in a read-only sandbox pass the whole script to `python3 -c`.
When the helper refuses a drawing, move or shorten the parts it names and run it again; never pad or repair the output
by hand.

Give each outside trigger one color and keep it along that trigger's path. Put triggers at the top, the part doing the
main work in the middle with a heavy border, and what stores state or keeps it alive underneath. Use outlines only,
never a filled background.

Draw three to eight parts, using the full width and at most 30 rows. Give each box a plain name and one short line
saying what it does, in words a newcomer knows. Leave out file names, paths, line numbers and lists of what was dropped.
Merge parts that only matter together. In a timeline, show the failure and the recovery as states, and say when the
example is invented.

### Send it unchanged

Print the drawing with a shell command, then paste that output into the reply character for character, including its
color tags and trailing spaces. Add no code fence of your own: the helper prints one where color tags do not render.

### Correct it before sending

Look for these four errors, which survive a first draft, by reopening the code behind each arrow: 1) one arrow covers
several targets, but only some are started or called there, so split it and find who really starts each part; 2) the
cited function is called only from tests, so find the caller that runs in production; 3) the step happens only under a
setting, platform or mode, so write that condition on its line; 4) the failure line stops at the retry, so say what
happens when retrying ends.

Then confirm the drawing shows who starts each part, where state is kept, and the main failure. Add at most two
sentences outside it, held to the same evidence. Draw it in the reply and write no file, because a committed
diagram goes stale.
