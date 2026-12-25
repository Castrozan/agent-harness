import { createStage } from "./stage.js";

const tailSeconds = 4;
const sampleRate = 48000;

async function send(path, body) {
  const response = await fetch(path, { method: "POST", body });
  if (!response.ok) throw new Error(`${path} answered ${response.status}`);
}

function reportFailure(reason) {
  return fetch("/failure", {
    method: "POST",
    body: String(reason?.stack ?? reason),
  });
}

function validateFilm(film) {
  for (const name of ["width", "height", "fps", "duration"]) {
    if (!(film[name] > 0))
      throw new Error(`film.${name} must be a positive number`);
  }
  const frameCount = film.duration * film.fps;
  if (Math.abs(frameCount - Math.round(frameCount)) > 1e-6) {
    throw new Error(
      `film.duration must hold a whole number of frames, not ${frameCount}`,
    );
  }
  for (const cut of film.cuts ?? []) {
    if (!(cut > 0 && cut < film.duration))
      throw new Error(`Cut ${cut} is outside the film`);
  }
}

function interleave(buffer, film) {
  const frameCount = Math.round(film.duration * sampleRate);
  const interleaved = new Float32Array(frameCount * 2);
  for (let channel = 0; channel < 2; channel += 1) {
    const samples = buffer.getChannelData(channel);
    for (let index = 0; index < frameCount; index += 1)
      interleaved[index * 2 + channel] = samples[index];
    if (!film.loop) continue;
    for (let index = frameCount; index < samples.length; index += 1) {
      interleaved[((index - frameCount) % frameCount) * 2 + channel] +=
        samples[index];
    }
  }
  return interleaved;
}

async function renderScore(film) {
  const { score } = await import("/project/score.js");
  const context = new OfflineAudioContext(
    2,
    Math.round((film.duration + tailSeconds) * sampleRate),
    sampleRate,
  );
  await score(context, film);
  await send("/score", interleave(await context.startRendering(), film));
}

async function run() {
  const request = await (await fetch("/request")).json();
  const { film, createFilm } = await import("/project/film.js");
  validateFilm(film);
  const width = Math.round((film.width * request.scale) / 2) * 2;
  const height = Math.round((film.height * request.scale) / 2) * 2;
  const totalFrames = Math.round(film.duration * film.fps);
  const { shot, drawFrame, graphicsName } = createStage(film, width, height);
  const plan = {
    width,
    height,
    totalFrames,
    graphicsName,
    fps: film.fps,
    duration: film.duration,
    loop: film.loop ?? false,
    cuts: film.cuts ?? [],
    hits: film.hits ?? [],
  };
  const frames = await (
    await fetch("/plan", { method: "POST", body: JSON.stringify(plan) })
  ).json();
  if (request.score) await renderScore(film);
  if (frames.length > 0) {
    const draw = await createFilm(shot);
    for (const frame of frames)
      await send(
        "/frame",
        drawFrame(draw, frame, request.samples ?? film.samples ?? 32),
      );
  }
  await send("/finished", "");
}

const originalConsoleError = console.error;
console.error = (...parts) => {
  originalConsoleError(...parts);
  reportFailure(parts.map(String).join(" "));
};
addEventListener("error", (event) =>
  reportFailure(event.error ?? event.message),
);
addEventListener("unhandledrejection", (event) => reportFailure(event.reason));
run().catch(reportFailure);
