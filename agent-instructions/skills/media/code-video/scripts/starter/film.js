import {
  fitWidth,
  loadFont,
  lunge,
  solidText,
  strike,
  studioEnvironment,
  visibleWidth,
} from "code-video/kit";
import { beat, cuts, duration, hits } from "./timeline.js";

export const film = {
  width: 1080,
  height: 1920,
  fps: 60,
  duration,
  cuts,
  hits,
  loop: false,
  samples: 32,
  shutter: 0.5,
  finish: (time) => ({ aberration: 0.001 + 0.006 * strike(time - cuts[0]) }),
};

export async function createFilm(shot) {
  const { THREE } = shot;
  const font = await loadFont();
  const camera = new THREE.PerspectiveCamera(35, shot.aspect, 0.1, 100);
  const material = new THREE.MeshStandardMaterial({
    color: 0xd8d8dc,
    metalness: 1,
    roughness: 0.18,
  });
  const words = ["FIRST", "SECOND"].map((word) => {
    const scene = new THREE.Scene();
    scene.environment = studioEnvironment(shot.renderer);
    scene.environmentIntensity = 0.45;
    const geometry = fitWidth(
      solidText(font, word),
      visibleWidth(camera, 8) * 0.8,
    );
    const mesh = new THREE.Mesh(geometry, material);
    scene.add(mesh);
    return { scene, mesh };
  });

  return (time) => {
    const { scene, mesh } = words[time < cuts[0] ? 0 : 1];
    mesh.rotation.y = (lunge(time / beat) - 4) * 0.12;
    camera.position.z = 8 - 0.6 * strike(time % beat, 6);
    shot.background(0x08080a);
    shot.render(scene, camera, { focus: camera.position.z, aperture: 0.03 });
  };
}
