---
name: ui
description: Design and build user interfaces with taste. Use for layout, usability, visual design, copy, states, or critiquing one.
---

### Authority and plan

An existing design system, a named reference or the user's own words outrank everything below: extend its components and
tokens, and never restyle a screen you were asked to fix. Otherwise, before any code, write a short plan and hold the
page to it. Name who opens the screen, the one thing they came to do, and what they must see first; put that first at
every width. Take one idea from the subject's own world (objects, materials, places, instruments, history) and derive
four to six named colours, the typefaces and their roles, the composition, and one signature element people would
describe to a friend. Reject the plan if it would suit another product after changing the name. Correct, tidy and
forgettable is a failure. When nobody has set a look, take the bolder of two plans that both serve the person.

### Question the expected form

State the assumption the usual screen rests on (alerts are a table, settings are a list, booking is a form) and find what
the person is really judging: time, distance, risk, sequence. Keep the new form only if it takes no more steps than the
expected one and explains itself without instructions. Disrupt the structure, never the controls: buttons, fields, links,
labels, keyboard use and undo behave as people already know.

### Make the direction visible

Let colour own real area: a field, a panel or a whole screen in the lead colour, not a neutral page with one tinted
button. Load a typeface with character for display when the page may; system fonts alone look unfinished. Give the
signature element real craft, drawn for this subject in SVG, canvas or CSS and fed by its real content. Break the even
stack of centred boxes with scale, overlap, asymmetry or a full bleed. Loud flat colour under huge plain type is a
default too: give the lead screen an image only this subject could have, built from texture, depth or repetition, at
least as large as the headline. Let one gesture rule the frame, spend the strongest contrast in one place, and draw tone
with grain or density instead of soft gradients. Keep reading text and controls off the texture.

### Borrow taste

Before planning a new look, when `$OBSIDIAN_HOME` is set, open `Second Brain/Atlas/Design & Digital Art MOC.md`, read
`What to steal` in the notes it links, and look at their images. Compare at least three pieces against the subject, take
the device not its colours, and rebuild it from the subject's own material. Never copy the artwork, and never quote a
private note in the page or a public repository. Saved art is mostly white on black: copying that gives every product
the same dark page with one orange accent.

### Working tools

A launch page or consumer app carries the direction at full strength. A working tool carries it on its first screen,
through colour, type and one signature view, while its rows and forms stay dense and calm. Emphasis is rare inside
working content: mark exceptions and leave the normal state plain, say a fact once per row, give each view one primary
action, and when people act on the worst item first, give that level alone a filled colour named in words. After the
first working version, remove what the person would not miss: counts nobody acts on, text repeating its heading, cards
around single items, labels describing how the thing was built.

### Refuse the default look

Justify each of these before using it: tiles of big numbers above a table, a grid of identical rounded cards, a coloured
stripe on one edge, small capitals above headings, purple gradients, cream paper with a serif and terracotta, near-black
with one neon accent, monospace as technical costume, emoji as icons, arrows after link text. When you remove one,
replace it with something from your plan, never plain grey and white.

### Flow, widths, states

Ask one question per step when the person may be unsure or on a phone; show every action as a visible, labelled control
and a row that opens needs a sign that it does. Recompose at each width instead of stacking the desktop: on a phone the
content the person came for belongs on the first screen, with filters behind a control. Let long names wrap or show in
full somewhere reachable. A signature image gets full size on the opening screen only, then shrinks to a strip. Before
opening a drawer or dialog check what it hides, and never stack one dialog on another.

Design empty, loading, error, partial, very long and very many with the care of the happy path. Reserve space so late
content never moves what someone is about to press, keep typed input on failure, offer undo, and keep filters, tabs and
the open item in the URL. Set `color-scheme` with a dark theme.

### Words and motion

Use the person's nouns, plain verbs and sentence case. A button names its result. An error says what happened and how to
fix it. Never use a placeholder as the only label. Keep the metaphor in the picture and out of the words, and check any
words naming a colour against the rendered page. Animate only to show where something came from or went, triggered by the
person, honouring reduced motion. Only the signature element may move by itself, slowly, with a pause control past five
seconds.

### Terminal interfaces

Rank with position, spacing and bold before colour, use the terminal's own palette so both themes work, and never carry
meaning by colour alone. Honour `NO_COLOR` and output that is not a terminal. Redraw on resize, state the minimum size
when not met, and keep the keys for the current view visible.

### Look before you finish

Never report an interface done from its source. Run `ui-look` on a web page (`--output`, `--widths`, `--scheme`,
`--state`, `--full-page`) and open every screenshot it saves, including each panel, form and error state through
`--state`. Its measurements catch overflow, contrast and small targets but not overlaps, emphasis, order or alignment.
For native and terminal interfaces, screenshot with the tool that controls them.

Look at the first screenshot as a stranger: if the plan's idea and signature are not obvious, push scale, colour or
composition and look again. Check that saved values appear on first load. Put the longest real word or name into every
width, open the narrowest and widest screenshot of every state, fix the worst difference, then use the main action once
from start to finish. Report which widths, states and actions you exercised and which you did not.
