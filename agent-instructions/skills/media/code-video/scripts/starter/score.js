import { createMixer } from "code-video/mixer";
import { bass, clap, hat, kick, metal } from "code-video/instruments";
import { at, beat, cuts } from "./timeline.js";

function playBeat(mixer, index) {
  kick(mixer, at(index));
  mixer.duckAt(at(index));
  hat(mixer, at(index + 0.5), { pan: 0.2 });
  if (index % 2 === 1) clap(mixer, at(index));
  const note = index % 4 === 3 ? 32 : 29;
  bass(mixer, at(index + 0.5), note, beat / 2, { duck: true });
}

export async function score(context, film) {
  const mixer = createMixer(context);
  for (let index = 0; index < film.duration / beat; index += 1)
    playBeat(mixer, index);
  for (const cut of cuts) metal(mixer, cut);
}
