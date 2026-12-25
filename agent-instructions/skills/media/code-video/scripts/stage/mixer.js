import { seededRandom } from "./kit.js";

export const noteFrequency = (midi) => 440 * 2 ** ((midi - 69) / 12);

export function saturationCurve(drive) {
  const curve = new Float32Array(2049);
  for (let index = 0; index < curve.length; index += 1) {
    curve[index] = Math.tanh((index / 1024 - 1) * drive) / Math.tanh(drive);
  }
  return curve;
}

export function noiseBuffer(context, seconds, seed, shape = () => 1) {
  const buffer = context.createBuffer(
    2,
    Math.ceil(seconds * context.sampleRate),
    context.sampleRate,
  );
  for (let channel = 0; channel < 2; channel += 1) {
    const random = seededRandom(seed + channel * 7919);
    const samples = buffer.getChannelData(channel);
    for (let index = 0; index < samples.length; index += 1) {
      samples[index] = (random() * 2 - 1) * shape(index / samples.length);
    }
  }
  return buffer;
}

export function decay(parameter, time, peak, seconds) {
  parameter.setValueAtTime(peak, time);
  parameter.exponentialRampToValueAtTime(
    Math.max(peak * 0.0005, 1e-5),
    time + seconds,
  );
}

export function createMixer(
  context,
  { reverbSeconds = 2.2, drive = 1.4 } = {},
) {
  const master = context.createGain();
  const glue = context.createWaveShaper();
  glue.curve = saturationCurve(drive);
  glue.oversample = "4x";
  master.connect(glue).connect(context.destination);
  const reverb = context.createConvolver();
  reverb.buffer = noiseBuffer(
    context,
    reverbSeconds,
    4001,
    (position) => (1 - position) ** 3,
  );
  const reverbSend = context.createGain();
  const reverbCut = context.createBiquadFilter();
  reverbCut.type = "highpass";
  reverbCut.frequency.value = 220;
  reverbSend.connect(reverbCut).connect(reverb).connect(master);
  const ducked = context.createGain();
  ducked.connect(master);

  function output({ level = 1, pan = 0, wet = 0, duck = false } = {}) {
    const gain = context.createGain();
    gain.gain.value = level;
    const panner = context.createStereoPanner();
    panner.pan.value = pan;
    gain.connect(panner).connect(duck ? ducked : master);
    if (wet > 0) {
      const send = context.createGain();
      send.gain.value = wet;
      panner.connect(send).connect(reverbSend);
    }
    return gain;
  }

  function duckAt(time, depth = 0.75, release = 0.22) {
    ducked.gain.setValueAtTime(1 - depth, time);
    ducked.gain.linearRampToValueAtTime(1, time + release);
  }

  return { context, master, output, duckAt };
}

export function tone(context, type, frequency, start, end) {
  const oscillator = context.createOscillator();
  oscillator.type = type;
  oscillator.frequency.value = frequency;
  oscillator.start(start);
  oscillator.stop(end);
  return oscillator;
}
