### Find the parts

For "how is it built" start from [building](../assets/building.py), the parts and what passes between them. For "what
happens when" or "how does it work" start from [timeline](../assets/timeline.py), one lane per actor. Do not ask which.

A part has its own job at run time: a process, service, page, or a module owning a responsibility; never a folder,
package or build file. Start from what starts, follow the main path from its outside trigger to its visible result, then
add stored state, external systems and the failure a user would notice.

Open the line behind every arrow and the error handling behind every failure: names and READMEs are not evidence. Remove
what you cannot find, or label it `unverified`. Label arrows with a specific verb and what is passed, never "uses".

### Draw

Never type boxes yourself. Write a throwaway script in the shape of the example against
[Drawing](../scripts/terminal_drawing.py), sized by `scripts/terminal_width.py`, and run it with `PYTHONPATH` set to
`scripts`. When the helper refuses a drawing, move or shorten parts; never repair its output by hand.

Three to eight parts, at most 30 rows: triggers on top, the main part in the middle with a heavy border, state beneath.
Each part gets a plain name and one short line a newcomer knows, no paths. A timeline shows the failure and recovery as
states.

### Send

Check the code once more for arrows that cover several targets when only some apply, functions called only from tests,
steps that depend on a setting, and what happens when retries end. Then paste the script's output character for
character, color tags and trailing spaces included, with no fence of your own and at most two sentences. Write no file.
