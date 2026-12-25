import * as THREE from "three";
import { createAverage, createFinish } from "./finish.js";
import { renderThroughLens } from "./lens.js";
import { lensPoint, sampleTime } from "./sampling.js";

function createRenderer(width, height) {
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  canvas.addEventListener("webglcontextlost", () => {
    throw new Error("The GPU context was lost");
  });
  const renderer = new THREE.WebGLRenderer({
    canvas,
    preserveDrawingBuffer: true,
  });
  renderer.setPixelRatio(1);
  renderer.setSize(width, height, false);
  renderer.autoClear = false;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  return renderer;
}

function createShot(renderer, sampleTarget, width, height) {
  const shot = {
    THREE,
    renderer,
    width,
    height,
    aspect: width / height,
    lens: { x: 0, y: 0 },
    background(color) {
      renderer.setRenderTarget(sampleTarget);
      renderer.setClearColor(color, 1);
      renderer.clear();
    },
    render(scene, camera, { focus, aperture = 0, clearDepth = true } = {}) {
      renderer.setRenderTarget(sampleTarget);
      if (clearDepth) renderer.clearDepth();
      if (!focus || !aperture) {
        renderer.render(scene, camera);
        return;
      }
      const lens = { x: shot.lens.x * aperture, y: shot.lens.y * aperture };
      renderThroughLens(renderer, scene, camera, lens, focus);
    },
  };
  return shot;
}

function createPixelReader(graphics, width, height) {
  const pixels = new Uint8Array(width * height * 4);
  return (frame) => {
    const { RGBA, UNSIGNED_BYTE } = graphics;
    graphics.readPixels(0, 0, width, height, RGBA, UNSIGNED_BYTE, pixels);
    const failure = graphics.getError();
    if (failure !== graphics.NO_ERROR)
      throw new Error(`WebGL error ${failure} at frame ${frame}`);
    return pixels;
  };
}

function nameGraphics(graphics) {
  const debugInformation = graphics.getExtension("WEBGL_debug_renderer_info");
  return graphics.getParameter(
    debugInformation?.UNMASKED_RENDERER_WEBGL ?? graphics.RENDERER,
  );
}

export function createStage(film, width, height) {
  const renderer = createRenderer(width, height);
  const graphics = renderer.getContext();
  const sampleTarget = new THREE.WebGLRenderTarget(width, height, {
    type: THREE.HalfFloatType,
    samples: 4,
  });
  const averageTarget = new THREE.WebGLRenderTarget(width, height, {
    type: THREE.FloatType,
    depthBuffer: false,
  });
  const average = createAverage(renderer, sampleTarget, averageTarget);
  const finishFrame = createFinish(renderer, averageTarget, width, height);
  const readPixels = createPixelReader(graphics, width, height);
  const shot = createShot(renderer, sampleTarget, width, height);

  function drawFrame(draw, frame, sampleCount) {
    average.begin(sampleCount);
    for (let sample = 0; sample < sampleCount; sample += 1) {
      shot.lens = sampleCount === 1 ? { x: 0, y: 0 } : lensPoint(sample);
      shot.background(0x000000);
      draw(sampleTime(film, frame, sample, sampleCount), shot);
      average.add();
    }
    finishFrame(film, frame);
    return readPixels(frame);
  }

  return { shot, drawFrame, graphicsName: nameGraphics(graphics) };
}
