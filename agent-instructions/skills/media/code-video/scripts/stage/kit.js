import * as THREE from "three";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import { FontLoader } from "three/addons/loaders/FontLoader.js";
import { TTFLoader } from "three/addons/loaders/TTFLoader.js";
import { TextGeometry } from "three/addons/geometries/TextGeometry.js";

export const clamp01 = (value) => Math.min(1, Math.max(0, value));
export const mix = (from, to, amount) => from + (to - from) * amount;
export const progress = (time, start, end) =>
  clamp01((time - start) / (end - start));
export const smooth = (amount) => amount * amount * (3 - 2 * amount);
export const easeOut = (amount, power = 4) => 1 - (1 - amount) ** power;
export const easeIn = (amount, power = 4) => amount ** power;
export const easeInOut = (amount, power = 4) =>
  amount < 0.5
    ? 0.5 * (2 * amount) ** power
    : 1 - 0.5 * (2 - 2 * amount) ** power;
export const strike = (elapsed, decay = 8) =>
  elapsed < 0 ? 0 : Math.exp(-elapsed * decay);

export function spring(elapsed, frequency = 3, damping = 0.45) {
  if (elapsed <= 0) return 0;
  const angular = frequency * Math.PI * 2;
  const damped = angular * Math.sqrt(1 - damping * damping);
  const envelope = Math.exp(-damping * angular * elapsed);
  return (
    1 -
    envelope *
      (Math.cos(damped * elapsed) +
        ((damping * angular) / damped) * Math.sin(damped * elapsed))
  );
}

export function lunge(beats, power = 4) {
  const whole = Math.floor(beats);
  return whole + easeOut(beats - whole, power);
}

export function seededRandom(seed) {
  let state = seed >>> 0;
  return () => {
    state = (state + 0x6d2b79f5) >>> 0;
    let mixed = Math.imul(state ^ (state >>> 15), 1 | state);
    mixed = (mixed + Math.imul(mixed ^ (mixed >>> 7), 61 | mixed)) ^ mixed;
    return ((mixed ^ (mixed >>> 14)) >>> 0) / 4294967296;
  };
}

export function studioEnvironment(renderer, blur = 0.02) {
  const generator = new THREE.PMREMGenerator(renderer);
  const texture = generator.fromScene(new RoomEnvironment(), blur).texture;
  generator.dispose();
  return texture;
}

export async function loadFont(url = "/fonts/Anton-Regular.ttf") {
  return new FontLoader().parse(await new TTFLoader().loadAsync(url));
}

export function solidText(
  font,
  text,
  { size = 1, depth = 0.25, bevel = 0.02, curveSegments = 10 } = {},
) {
  const geometry = new TextGeometry(text, {
    font,
    size,
    depth,
    curveSegments,
    bevelEnabled: bevel > 0,
    bevelThickness: bevel,
    bevelSize: bevel,
    bevelSegments: 4,
  });
  geometry.center();
  return geometry;
}

export function fitWidth(geometry, width) {
  geometry.computeBoundingBox();
  const scale =
    width / (geometry.boundingBox.max.x - geometry.boundingBox.min.x);
  return geometry.scale(scale, scale, scale);
}

export function visibleWidth(camera, distance) {
  return (
    2 *
    distance *
    Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) *
    camera.aspect
  );
}
