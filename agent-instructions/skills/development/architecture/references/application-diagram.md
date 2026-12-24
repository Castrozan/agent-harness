### Pick the one question

Open the [template](../assets/application-diagram.txt) first; the drawing keeps its shape, marks and closing lines.

Answer the request with one drawing. For a whole application, draw the parts that run and what passes between them,
which is a C4 container view. For "how does X work" or "what happens when", draw only the parts X crosses, in the order
it crosses them, which is a C4 dynamic view. Ask nothing; state the question you chose in the title.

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

### Fit one screen

Fill the template in a fenced `text` block, at most 100 columns and 45 lines, with three to eight parts. Boxes stay open
on the right so nothing can misalign. Run parts down the page in the order of the main path, and write side connections
inside the part that acts. Merge parts that only matter together, and name what you dropped under `Left out`.

Name each part by what it does, followed by its name in the code when that differs. Explain any term a newcomer to the
application would not know in the part's own line.

### Correct it before sending

Look for these four errors, which survive a first draft, by reopening the code behind each number: 1) one arrow covers
several targets, but only some are started or called there, so split it and find who really starts each part; 2) the
cited function is called only from tests, so find the caller that runs in production; 3) the step happens only under a
setting, platform or mode, so write that condition on its line; 4) the failure line stops at the retry, so say what
happens when retrying ends.

Then confirm the drawing shows who starts each part, where state is kept, and the main failure. Add at most two
sentences outside it, held to the same evidence. Draw it in the reply and write no file, because a committed
diagram goes stale.
