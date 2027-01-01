---
name: ui
description: Design, build or critique an interface, how it looks and how it is used.
---

### Follow the best one

Before designing, find which existing screens of this kind people praise, open two or three and measure them with
`ui-look`. Follow the best one's layout, order, sizes and way of showing, name it to Lucas, and invent only what it
lacks. Live dashboards that open without an account: [Plausible](https://plausible.io/plausible.io),
[Home Assistant](https://demo.home-assistant.io), [GitHub Status](https://www.githubstatus.com).

The look stays the product's own: one signature element from its real content. Avoid the generated look: identical
rounded cards, coloured edge stripes, small capitals over headings, purple gradients, cream with serif and terracotta,
near-black with one neon accent, monospace as costume, emoji as icons.

### Show it, do not write it

Lucas looks, he does not read: he refused a dashboard with 454 words on its first screen, where those three hold 68 to
147. People [read a fifth of a page](https://www.nngroup.com/articles/how-little-do-users-read/) and
[skip paragraphs](https://arxiv.org/html/2608.06845v1).

A dashboard is [one screen](https://www.perceptualedge.com/articles/Whitepapers/Common_Pitfalls.pdf) of pictures,
[bars, positions](https://www.nngroup.com/articles/dashboards-preattentive/) and large numbers beside what they compare
to. What needs the person comes first; [colour marks only that](https://www.automation.com/article/the-high-performance-hmi)
and the normal stays quiet.

Write names and labels of one to three words, no sentence, subtitle, note or explanation, and
[nothing under 14 px](https://service-manual.ons.gov.uk/data-visualisation/build-specifications/typography). Text that
does not fit is cut, never shrunk or greyed. The rest opens by clicking the thing it is about, one at a time, and a mark
shows that it opens.

### Keep the person working

Keep what a choice depends on in view, never under a dialog. Start an action from the thing it concerns, already filled
in. Show what is unavailable before it is chosen, and answer a refusal with the nearest choice that works.

Typed work survives a stray click, Escape, a failed save and a refresh. A late save changes only its own item. Prefer
undo to a confirmation. When a control disappears, focus moves on without opening the next thing.

### Share a canvas

To shape a design with Lucas, draw it with Claude Code's `/design` tools, give him the link, and before every change
read his comments and keep what he edited.

### Look, then use it

Run `ui-look` and open every screenshot, with each panel, form, empty and error state and the longest real content. Cut
until its word counts are no higher than the example's. Then look for five seconds: what is happening, what needs the
person and whether it improves must be plain without reading.

Do the main task by keyboard and at phone width, badly: leave halfway, start a second action while the first saves, fail
and retry. Fix what lost work, hid something or took a step too many.
