import { decay, noiseBuffer, noteFrequency, saturationCurve, tone } from "./mixer.js";

export function kick(mixer, time, options = {}) {
  const { context } = mixer;
  const { pitch = 48, seconds = 0.34, ...route } = options;
  const out = mixer.output({ level: 0.95, ...route });
  const body = tone(context, "sine", pitch, time, time + seconds);
  const envelope = context.createGain();
  body.frequency.setValueAtTime(pitch * 5, time);
  body.frequency.exponentialRampToValueAtTime(pitch, time + 0.07);
  decay(envelope.gain, time, 1, seconds);
  body.connect(envelope).connect(out);
}

export function noiseHit(mixer, time, options = {}) {
  const { context } = mixer;
  const {
    seconds = 0.18,
    filter = "bandpass",
    frequency = 1800,
    resonance = 0.8,
    seed = 11,
    ...route
  } = options;
  const source = context.createBufferSource();
  source.buffer = noiseBuffer(context, seconds, seed);
  const shaping = context.createBiquadFilter();
  shaping.type = filter;
  shaping.frequency.value = frequency;
  shaping.Q.value = resonance;
  const envelope = context.createGain();
  decay(envelope.gain, time, 1, seconds);
  source
    .connect(shaping)
    .connect(envelope)
    .connect(mixer.output({ level: 0.5, ...route }));
  source.start(time);
}

export const clap = (mixer, time, options = {}) =>
  noiseHit(mixer, time, { wet: 0.25, seed: 23, ...options });

export const hat = (mixer, time, options = {}) =>
  noiseHit(mixer, time, {
    filter: "highpass",
    frequency: 8000,
    seconds: 0.05,
    level: 0.18,
    seed: 37,
    ...options,
  });

export function bass(mixer, time, midi, seconds, options = {}) {
  const { context } = mixer;
  const { drive = 5, slideFrom, ...route } = options;
  const frequency = noteFrequency(midi);
  const oscillator = tone(
    context,
    "sine",
    frequency,
    time,
    time + seconds + 0.02,
  );
  if (slideFrom !== undefined) {
    oscillator.frequency.setValueAtTime(noteFrequency(slideFrom), time);
    oscillator.frequency.exponentialRampToValueAtTime(
      frequency,
      time + Math.min(0.12, seconds / 2),
    );
  }
  const shaper = context.createWaveShaper();
  shaper.curve = saturationCurve(drive);
  shaper.oversample = "4x";
  const envelope = context.createGain();
  envelope.gain.setValueAtTime(0, time);
  envelope.gain.linearRampToValueAtTime(1, time + 0.006);
  envelope.gain.exponentialRampToValueAtTime(0.35, time + seconds * 0.9);
  envelope.gain.linearRampToValueAtTime(0, time + seconds);
  oscillator
    .connect(shaper)
    .connect(envelope)
    .connect(mixer.output({ level: 0.4, ...route }));
}

export function pluck(mixer, time, midi, options = {}) {
  const { context } = mixer;
  const {
    seconds = 0.35,
    type = "square",
    brightness = 3500,
    ...route
  } = options;
  const frequency = noteFrequency(midi);
  const filter = context.createBiquadFilter();
  filter.type = "lowpass";
  filter.frequency.setValueAtTime(brightness, time);
  filter.frequency.exponentialRampToValueAtTime(
    Math.max(200, brightness * 0.15),
    time + seconds,
  );
  const envelope = context.createGain();
  decay(envelope.gain, time, 0.5, seconds);
  tone(context, type, frequency, time, time + seconds).connect(filter);
  tone(context, type, frequency * 1.498, time, time + seconds).connect(filter);
  filter
    .connect(envelope)
    .connect(mixer.output({ level: 0.25, wet: 0.2, ...route }));
}

export function pad(mixer, time, midis, seconds, options = {}) {
  const { context } = mixer;
  const { attack = 0.6, release = 0.8, brightness = 1400, ...route } = options;
  const filter = context.createBiquadFilter();
  filter.type = "lowpass";
  filter.frequency.value = brightness;
  const envelope = context.createGain();
  envelope.gain.setValueAtTime(0, time);
  envelope.gain.linearRampToValueAtTime(
    1 / midis.length,
    time + Math.min(attack, seconds / 2),
  );
  envelope.gain.setValueAtTime(
    1 / midis.length,
    time + Math.max(seconds - release, seconds / 2),
  );
  envelope.gain.linearRampToValueAtTime(0, time + seconds);
  for (const midi of midis) {
    for (const detune of [-7, 0, 6]) {
      const oscillator = tone(
        context,
        "sawtooth",
        noteFrequency(midi),
        time,
        time + seconds,
      );
      oscillator.detune.value = detune;
      oscillator.connect(filter);
    }
  }
  filter
    .connect(envelope)
    .connect(mixer.output({ level: 0.22, wet: 0.35, ...route }));
}

export function sweep(mixer, time, seconds, options = {}) {
  const { context } = mixer;
  const { from = 300, to = 6000, rising = true, seed = 53, ...route } = options;
  const source = context.createBufferSource();
  source.buffer = noiseBuffer(context, seconds, seed);
  const filter = context.createBiquadFilter();
  filter.type = "bandpass";
  filter.Q.value = 1.6;
  filter.frequency.setValueAtTime(from, time);
  filter.frequency.exponentialRampToValueAtTime(to, time + seconds);
  const envelope = context.createGain();
  envelope.gain.setValueAtTime(rising ? 0.001 : 1, time);
  envelope.gain.exponentialRampToValueAtTime(
    rising ? 1 : 0.001,
    time + seconds,
  );
  source
    .connect(filter)
    .connect(envelope)
    .connect(mixer.output({ level: 0.35, wet: 0.2, ...route }));
  source.start(time);
}

export function metal(mixer, time, options = {}) {
  const { context } = mixer;
  const {
    pitch = 420,
    seconds = 0.9,
    partials = [1, 2.76, 5.4, 8.93],
    ...route
  } = options;
  const out = mixer.output({ level: 0.2, wet: 0.35, ...route });
  partials.forEach((partial, index) => {
    const envelope = context.createGain();
    decay(envelope.gain, time, 1 / (index + 1), seconds / (index + 1));
    tone(context, "sine", pitch * partial, time, time + seconds)
      .connect(envelope)
      .connect(out);
  });
}
