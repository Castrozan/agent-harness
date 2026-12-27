---
name: ui
description: Design, build or critique an interface; layout, usability, copy, states.
---

### Plan first

An existing design system, a named reference or the user's words outrank everything below: extend its components, never
restyle what you were asked to fix. Otherwise write a short plan and hold to it: who opens the screen, the one thing
they came for, what they must see first at each width, four to six named colours, typefaces and their roles, and one
signature element people would describe to a friend. Reject a plan that would suit another product after renaming. When
nobody set a look, take the bolder of two that both work.

Name the assumption the usual screen rests on, such as alerts being a table, and what the person is really judging. Keep
a new form only if it takes no more steps and explains itself. Change structure, never how controls behave.

### Make it visible

Let the lead colour own real area, load a display typeface with character, and draw the signature element in SVG, canvas
or CSS from real content. A working tool shows its direction on the first screen while rows and forms stay dense and
calm. With `$OBSIDIAN_HOME` set, read "What to steal" in the notes linked from
`Second Brain/Atlas/Design & Digital Art MOC.md`: take the device, not the colours, and never copy artwork or quote a
private note.

Justify before using them: big-number tiles, grids of identical rounded cards, coloured edge stripes, small capitals
over headings, purple gradients, cream with serif and terracotta, near-black with one neon accent, monospace as costume,
emoji as icons. Replace one with something from your plan, not with grey.

### States

Mark exceptions and leave the normal state plain, with one primary action per view. Design empty, loading, error,
partial, very long and very many. Late content never moves what someone is about to press; keep typed input on failure
and filters in the URL; set `color-scheme` with a dark theme and honour reduced motion. Terminal interfaces rank by
position and bold before colour, honour `NO_COLOR` and redraw on resize.

### Look before you finish

Run `ui-look` on a page and open every screenshot, with each panel, form and error state and the longest real word at
every width. It measures overflow, contrast and target size, not emphasis or order: judge those as a stranger would. Say
which widths and states you exercised.
