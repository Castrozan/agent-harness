import { createMixer } from "code-video/mixer";
import { bass, clap, hat, kick, metal } from "code-video/instruments";
import { at, beat, cuts } from "./timeline.js";

export async function score(context, film) {
  const mixer = createMixer(context);
  for (let index = 0; index < film.duration / beat; index += 1) {
    kick(mixer, at(index));
    mixer.duckAt(at(index));
    hat(mixer, at(index + 0.5), { pan: 0.2 });
    if (index % 2 === 1) clap(mixer, at(index));
    bass(mixer, at(index + 0.5), 29 + (index % 4 === 3 ? 3 : 0), beat / 2, {
      duck: true,
    });
  }
  for (const cut of cuts) metal(mixer, cut);
}
