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

export function sampleTime(film, frame, sample, sampleCount) {
  const shutter = film.shutter ?? 0.5;
  const center = frame / film.fps;
  const offset = ((sample + 0.5) / sampleCount - 0.5) * (shutter / film.fps);
  const boundaries = [0, ...(film.cuts ?? []), film.duration];
  const halfFrame = 0.25 / film.fps;
  const shotStart =
    boundaries.findLast((boundary) => boundary <= center + halfFrame) ?? 0;
  const shotEnd =
    boundaries.find((boundary) => boundary > center + halfFrame) ??
    film.duration;
  const time = center + offset;
  if (film.loop && time < 0) return film.duration + time;
  return Math.min(Math.max(time, shotStart), shotEnd - 1e-6);
}
