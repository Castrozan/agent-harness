---
name: ui
description: Design and build user interfaces with taste. Use for layout, usability, visual design, copy, states and responsiveness of web pages, app screens, panels and terminal UIs, or to critique one.
---

### Start from the person

Name who opens the screen, the one thing they came to do, and what they must see first to do it. Put that first at every
width and give it the most weight. When the request leaves these open, choose them from the subject and say what you
chose.

An existing design system, a named reference or the user's own words outrank everything below. Extend the components and
tokens already there, and never restyle a screen you were asked to fix.

### Spend emphasis once

Emphasis works only while it is rare. Mark exceptions and leave the normal state plain: a badge on every row, a colour
on every status or a stripe down every card says nothing. Say a fact once per row, not as a badge, a colour and a
caption together.

Build hierarchy from order, space, size and weight before adding a box, border, colour or icon. Give each view one
primary action.

### Delete before polishing

After the first working version, remove what the person would not miss, then do it once more. Usual finds are counts
nobody acts on, text that repeats its heading or button, and filters for a list short enough to scan. Cards around
single items and labels describing how the thing was built go too.

### Refuse the default look

Generated interfaces converge, so justify each of these before using it. In layout: tiles of big numbers above a table,
a grid of identical rounded cards, a coloured stripe on one edge, small capitals above headings. In colour: purple
gradients, cream paper with a serif and terracotta, near-black with one neon accent. In detail: monospace as a technical
costume, emoji as icons, arrows after link text.

Take colour, type and density from the subject instead, and make one deliberate choice this screen would lose if it
belonged to another product. A tool used all day earns density and quiet; a page read once earns more character.

### Lay out for each width

Recompose at each width instead of stacking the desktop: on a phone the content the person came for belongs on the first
screen, with filters and summaries behind a control. Share one left edge between header and content. Let long names
wrap, or show the full text somewhere reachable by touch and keyboard.

Before opening a drawer or dialog, check what it hides. Keep in view what the person compares against, and never stack
one dialog on another.

### Cover the states

Design empty, loading, error, partial, very long and very many with the same care as the happy path. Reserve space so
late content never moves what someone is about to press. After an action, show what changed where it changed, keep typed
input on failure, and offer undo where it is possible.

Keep filters, tabs and the open item in the URL. Set `color-scheme` with a dark theme, or native date and select
controls keep dark icons on dark fields.

### Write the words

Use the person's nouns, plain verbs and sentence case. A button names its result and keeps that name in the message that
follows. An error says what happened and how to fix it. Never use a placeholder as the only label or hint.

### Move only to explain

Animate to show where something came from or went, triggered by the person. Skip entrance effects on sections and hover
effects on things that are not clickable. Honour reduced motion.

### Terminal interfaces

Rank with position, spacing and bold before colour, use the terminal's own palette so both themes work, and never carry
meaning by colour alone. Honour `NO_COLOR` and output that is not a terminal. Redraw on resize, state the minimum size
when it is not met, and keep the keys for the current view visible.

### Look before you finish

Code that reads well still renders badly, so never report an interface done from its source. Run `ui-look` on a web
page and open the screenshots it saves, including each panel, form and error state through its state option. Its
measurements catch overflow, contrast and small targets; only your eyes catch emphasis, order and alignment. For native
and terminal interfaces, take the screenshot with the tool that controls them.

Open at least the narrowest and widest screenshot of every state. In each, note to yourself the first thing you notice,
compare it with what the person came for, fix the worst difference and look again. Then use the main action once from
start to finish. Report which widths, states and actions you exercised and which you did not.
