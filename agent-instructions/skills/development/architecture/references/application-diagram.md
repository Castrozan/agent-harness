### Find the parts

For "how is it built" start from [building](../assets/building.py), the parts and what passes between them. For "what
happens when" or "how does it work" start from [timeline](../assets/timeline.py), one lane per actor. Do not ask which.

A part has its own job at run time, never a folder or package. Read the line behind every arrow; label what you cannot
find `unverified`. Include stored state, external systems and the failure a user would notice.

### Draw and send

Never type boxes yourself. Write a throwaway script shaped like the example against
[Drawing](../scripts/terminal_drawing.py), sized by `scripts/terminal_width.py`, and run it with `PYTHONPATH` set to
`scripts`. Three to eight parts, at most 30 rows, each with a plain name and one short line a newcomer knows, no paths.

Paste the output character for character, color tags and trailing spaces included, with no fence of your own and at most
two sentences. Write no file.
