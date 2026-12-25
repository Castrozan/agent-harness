function radicalInverse(index, base) {
  let result = 0;
  let fraction = 1 / base;
  for (
    let remaining = index;
    remaining > 0;
    remaining = Math.floor(remaining / base)
  ) {
    result += (remaining % base) * fraction;
    fraction /= base;
  }
  return result;
}

export function lensPoint(sample) {
  const radius = Math.sqrt(radicalInverse(sample + 1, 2));
  const angle = radicalInverse(sample + 1, 3) * Math.PI * 2;
  return { x: Math.cos(angle) * radius, y: Math.sin(angle) * radius };
}

function shotAround(film, moment) {
  const boundaries = [0, ...(film.cuts ?? []), film.duration];
  return {
    start: boundaries.findLast((boundary) => boundary <= moment) ?? 0,
    end: boundaries.find((boundary) => boundary > moment) ?? film.duration,
  };
}

export function sampleTime(film, frame, sample, sampleCount) {
  const shutter = film.shutter ?? 0.5;
  const center = frame / film.fps;
  const offset = ((sample + 0.5) / sampleCount - 0.5) * (shutter / film.fps);
  const time = center + offset;
  if (film.loop && time < 0) return film.duration + time;
  const shot = shotAround(film, center + 0.25 / film.fps);
  return Math.min(Math.max(time, shot.start), shot.end - 1e-6);
}
