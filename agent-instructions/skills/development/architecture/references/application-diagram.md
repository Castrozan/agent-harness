---
name: application-diagram
---

### One question, one drawing

For an application's architecture, draw the [building](../assets/building.py): the parts that run and what passes
between them, a C4 container view. For "what happens when" or "how does X work", draw the [timeline](../assets/timeline.py):
one lane per actor, time running right. Ask nothing.

### Parts, not files

A part has its own job at run time: a process, service, page, or inside one process the module owning a responsibility.
Folders, packages, build files and dependency graphs are not parts. Find them from what starts (service definitions,
entry points, event and hotkey registrations), follow the main path from its outside trigger to its visible result, then
add the stored state, the external systems and the failure a user would notice.

### Earn every arrow

Open the line that makes each call, write or read before drawing it, and point the arrow from the side that acts. Open
the error handling behind each failure line the same way: a fallback or retry often contradicts the README. A name, a
README or a manifest is not evidence. Remove what you could not find in code, or label it `unverified` when the drawing
makes no sense without it. Label each arrow with a specific verb and what is passed, never "uses" or "calls".

### Draw with the helper

Never type boxes or arrows yourself. Read the matching example in `assets`, then write a throwaway script in its shape
against [Drawing](../scripts/terminal_drawing.py), sized to the columns `python3 scripts/terminal_width.py` prints. Run
it with `PYTHONPATH` set to the `scripts` directory; in a read-only sandbox pass the whole script to `python3 -c`. When
the helper refuses a drawing, move or shorten the parts it names and run it again; never pad or repair the output by
hand.

Give each outside trigger one color and keep it along that trigger's path. Triggers go at the top, the part doing the
main work in the middle with a heavy border, and what stores state or keeps it alive underneath. Outlines only, never a
filled background. Draw three to eight parts using the full width and at most 30 rows. Give each box a plain name and one
short line saying what it does, in words a newcomer knows. Leave out file names, paths, line numbers and lists of what
was dropped. Merge parts that only matter together. In a timeline show the failure and the recovery as states, and say
when the example is invented.

### Send it unchanged

Print the drawing with a shell command, then paste that output into the reply character for character, including its
color tags and trailing spaces. Add no code fence of your own: the helper prints one where color tags do not render.

### Correct it before sending

Reopen the code behind each arrow and look for four errors that survive a first draft: one arrow covers several targets
but only some are started or called there, so split it; the cited function is called only from tests, so find the caller
that runs in production; the step happens only under a setting, platform or mode, so write that condition on its line; the
failure line stops at the retry, so say what happens when retrying ends. Confirm the drawing shows who starts each part,
where state is kept, and the main failure. Add at most two sentences outside it, held to the same evidence. Draw it in the
reply and write no file, because a committed diagram goes stale.
