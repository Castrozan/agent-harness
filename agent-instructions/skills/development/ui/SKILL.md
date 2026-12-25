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

### Commit to a direction

Before any code, write a short design plan and hold the page to it. Name one idea taken from the subject's own world:
its objects, materials, places, instruments or history. Then derive from it four to six named colours, the typefaces and
their roles, the composition, and one signature element people would describe to a friend.

Reject the plan if it would suit another product after changing the name, and write a second one. Correct, tidy and
forgettable is a failure, not a safe result. When nobody has set a look, take the bolder of two plans that both serve
the person.

### Question the expected form

An ordinary request deserves an invention too. In the plan, describe the screen everyone builds for this job, then name
the assumption it rests on: that alerts are a table, settings are a list, booking is a form. Find what the person is
really judging, such as time, distance, risk or sequence, and make that the thing they see and handle.

Keep the new form only if it reaches the goal in no more steps than the expected one and explains itself without
instructions. Disrupt the structure, never the controls: buttons, fields, links, labels, keyboard use and undo behave as
people already know. When the form is spatial or drawn, every item in it is still a real, named control.

### Make the direction visible

Let colour own real area: a full field, a panel or a whole screen in the lead colour, not a neutral page with one tinted
button. Choose a typeface with character for display and load it when the page may; system fonts alone look unfinished.
Set display type large enough to be a shape in the composition.

Give the signature element real craft: an illustration, chart, map, instrument or type treatment drawn for this subject
in SVG, canvas or CSS and fed by its real content. Break the even stack of centred boxes with scale, overlap, asymmetry
or a full bleed. Keep everything around the signature quiet so it reads.

### Borrow from saved taste

Before planning a new look, study what the user saved as worth stealing. When `$OBSIDIAN_HOME` is set, open
`Second Brain/Atlas/Design & Digital Art MOC.md` in it, read `What to steal` in the notes it links, and look at their
images. For a page section, compare real examples from the galleries noted there.

Compare at least three pieces against the subject, then take one device from the closest, name both in the plan, and
rebuild the device from the subject's own material. Never copy the artwork, and never quote a private note in the page
or a public repository.

Take the device, not its colours. Much saved art is white on black, and copying that gives every product the same dark
page with one orange accent. Colour and typeface still come from the subject; heavy condensed capitals are a reflex, so
use them only when the subject itself speaks that way.

### Compose like a picture

Loud flat colour under huge plain type is a default too. Give the lead screen an image only this subject could have,
built from texture, depth, repetition or collage, so that it would still hold with its words removed. Put it on the
first screen at every width, at least as large as the headline.

Let one gesture rule the frame: a line that ignores panel borders, two shapes that meet, one thing rising while the
rest falls. Spend the strongest contrast in one place and keep the rest dark or quiet enough to earn it. Repeat one
primitive until it becomes the pattern.

Draw tone with grain or density instead of soft gradients. Use the subject's real words, marks and printed matter as
texture, and limit the palette to that source. Keep reading text and controls off the texture.

### Match boldness to use

A page met once, a launch or a consumer app carries the direction at full strength. A working tool carries it on its
first screen, through colour, type and one signature view that does the main job, while its remaining rows and forms
stay dense and calm. Stress, age or a small screen raises the need for clarity, not for blandness: use the boldness to
make the one important thing unmissable.

### Spend emphasis once

Inside working content, emphasis is rare. Mark exceptions and leave the normal state plain: a badge on every row, a
colour on every status or a stripe down every card says nothing. Say a fact once per row, not as a badge, a colour and a
caption together. Give each view one primary action.

When people act on the worst item first, that level alone gets a filled colour across its row, still named in words, so
it is found without reading. A small coloured label is too quiet for it.

### Delete before polishing

After the first working version, remove what the person would not miss, then do it once more. Usual finds are counts
nobody acts on, text that repeats its heading or button, and filters for a list short enough to scan. Cards around
single items and labels describing how the thing was built go too.

### Refuse the default look

Generated interfaces converge, so justify each of these before using it. In layout: tiles of big numbers above a table,
a grid of identical rounded cards, a coloured stripe on one edge, small capitals above headings. In colour: purple
gradients, cream paper with a serif and terracotta, near-black with one neon accent. In detail: monospace as a technical
costume, emoji as icons, arrows after link text.

Avoiding these is not a direction. When you remove one, replace it with something from your plan, never with plain grey
and white.

### Fit the flow to the person

Ask one question per step when the task is rare, the person may be unsure or the screen is a phone. Keep everything on
one screen when they repeat the task daily. Show every action as a visible, labelled control; a row that opens when
pressed needs a sign that it does.

### Lay out for each width

Recompose at each width instead of stacking the desktop: on a phone the content the person came for belongs on the first
screen, with filters and summaries behind a control. Share one left edge between header and content. Let long names
wrap, or show the full text somewhere reachable by touch and keyboard.

On a phone, the signature image gets its full size on the opening screen only. From the second step on, shrink it to a
strip so the choices start in the top third, and show which step of how many this is.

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

Keep the metaphor in the picture and out of the words. A headline states the plain fact, such as "Your password is
weak", never a line that needs the picture explained. Check any words naming a colour against the rendered page.

### Move only to explain

Animate to show where something came from or went, triggered by the person. Skip entrance effects on sections and hover
effects on things that are not clickable. Honour reduced motion.

Only the signature element may move by itself: slowly, as one gesture, and with a pause control when it runs longer
than five seconds.

### Terminal interfaces

Rank with position, spacing and bold before colour, use the terminal's own palette so both themes work, and never carry
meaning by colour alone. Honour `NO_COLOR` and output that is not a terminal. Redraw on resize, state the minimum size
when it is not met, and keep the keys for the current view visible.

### Look before you finish

Code that reads well still renders badly, so never report an interface done from its source. Run `ui-look` on a web
page and open the screenshots it saves, including each panel, form and error state through its state option. Its
measurements catch overflow, contrast and small targets; only your eyes catch emphasis, order and alignment. For native
and terminal interfaces, take the screenshot with the tool that controls them.

Look at the first screenshot as a stranger: if the plan's idea and signature are not obvious, the page is too timid, so
push scale, colour or composition and look again. Check that saved values appear on first load.

Display type breaks on the value you did not try. Put its longest real word or name into every width and confirm that it
covers no text or control; `ui-look` does not report overlaps.

Open at least the narrowest and widest screenshot of every state. In each, note to yourself the first thing you notice,
compare it with what the person came for, fix the worst difference and look again. Then use the main action once from
start to finish. Report which widths, states and actions you exercised and which you did not.
