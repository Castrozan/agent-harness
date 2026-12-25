---
name: code-video
description: Create a finished video with sound entirely from code, using three.js and synthesised music. Use to make a video, showreel, launch film, loop or animated explainer.
---

### Choosing this path

Use this skill whenever code can draw the picture: it calls no paid provider and renders on this machine's GPU. Use
[media-generation](../media-generation/SKILL.md) for photographic footage, generated voices or an existing native
composition. A narrated film takes its voice from there, within the user's budget.

### Outcome

Deliver one MP4 the user would show to a stranger. Settle open choices yourself: default to 20 seconds, vertical
1080x1920, 60 fps, with music. Keep the project and renders outside any repository unless the user names one.

### Working order

Work in this order: 1) Read the subject's real material, so every claim, number and name on screen is true; 2) read the
[film craft](references/craft.md) and write its shot list beside the project before any scene code; 3) run `code-video
new` and read the three starter files, which show the whole contract; 4) build one shot at a time and look at a `still`
before starting the next; 5) write the score from the same `timeline.js`; 6) inspect, repair and repeat; 7) render at
full quality in the background, run `check`, then look at frames taken from the delivered file. After a change to the
sound alone, use `rescore`, which keeps the drawn frames.

### Contract

`createFilm` returns a function of time alone. Each frame averages several draws at shifted times, so state carried
between calls smears. Never use `Math.random`, `Date`, timers or a stepped simulation; use `seededRandom` and
closed-form motion, or compute a simulation into arrays before returning.

List every hard cut in `film.cuts`: averaging stops at a listed cut, while an unlisted one leaves a ghost of both
shots. List in `film.hits` only impacts that must be heard. Create scenes, lights and materials in the setup, because
allocating inside the frame function exhausts the GPU. Colors above 1 glow. Helpers are exported by `code-video/kit`,
`code-video/mixer` and `code-video/instruments`; the paths in the installed command lead to their source.

### Inspection

Judge images, never code. Draw a whole-film `sheet`, a `sheet --cuts`, then full-quality stills of the busiest moment
and of every shot with words. Repair cropped or covered words, words gone before they can be read, empty or muddy
frames, shots that look alike, cuts with nothing linking their sides, and flicker between neighbouring frames. Ghosted
edges in a draft come from its few samples; judge blur only at full quality.

A clean `check` is not acceptance, because it cannot judge beauty or music.

### Delivery report

Report in this order: the film's path, its idea in one sentence, length and size, render time, `check` findings left in
place with the reason, and what you could not judge. You cannot hear the music, so always say so.
