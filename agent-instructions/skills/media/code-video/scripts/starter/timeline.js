export const beatsPerMinute = 120;
export const beat = 60 / beatsPerMinute;
export const at = (beats) => beats * beat;

export const cuts = [at(4)];
export const hits = [at(0), at(4)];
export const duration = at(8);
