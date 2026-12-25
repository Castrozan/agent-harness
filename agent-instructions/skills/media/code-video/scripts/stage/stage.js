import * as THREE from "three";
import { UnrealBloomPass } from "three/addons/postprocessing/UnrealBloomPass.js";
import { lensPoint, sampleTime } from "./sampling.js";
import { accumulateFragmentShader, finishFragmentShader, fullScreenVertexShader } from "./shaders.js";

const defaultFinish = {
  exposure: 1,
  bloom: 0.35,
  bloomRadius: 0.6,
  bloomThreshold: 1,
  aberration: 0.001,
  vignette: 0.35,
  grain: 0.03,
  flash: 0,
  flashColor: 0xffffff,
};

export function createStage(film, width, height) {
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  const renderer = new THREE.WebGLRenderer({
    canvas,
    preserveDrawingBuffer: true,
  });
  renderer.setPixelRatio(1);
  renderer.setSize(width, height, false);
  renderer.autoClear = false;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  const graphics = renderer.getContext();
  canvas.addEventListener("webglcontextlost", () => {
    throw new Error("The GPU context was lost");
  });

  const sampleTarget = new THREE.WebGLRenderTarget(width, height, {
    type: THREE.HalfFloatType,
    samples: 4,
  });
  const averageTarget = new THREE.WebGLRenderTarget(width, height, {
    type: THREE.FloatType,
    depthBuffer: false,
  });
  const bloomPass = new UnrealBloomPass(
    new THREE.Vector2(width, height),
    0,
    0,
    0,
  );
  bloomPass.renderToScreen = false;
  bloomPass.setSize(width, height);

  const flatCamera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  const fullScreenPlane = new THREE.PlaneGeometry(2, 2);
  const accumulateMaterial = new THREE.ShaderMaterial({
    uniforms: {
      sampleImage: { value: sampleTarget.texture },
      weight: { value: 1 },
    },
    vertexShader: fullScreenVertexShader,
    fragmentShader: accumulateFragmentShader,
    blending: THREE.CustomBlending,
    blendSrc: THREE.OneFactor,
    blendDst: THREE.OneFactor,
    depthTest: false,
    depthWrite: false,
    transparent: true,
  });
  const finishMaterial = new THREE.ShaderMaterial({
    uniforms: {
      averagedImage: { value: averageTarget.texture },
      exposure: { value: 1 },
      aberration: { value: 0 },
      vignette: { value: 0 },
      grain: { value: 0 },
      flash: { value: 0 },
      flashColor: { value: new THREE.Color() },
      frameSeed: { value: 0 },
    },
    vertexShader: fullScreenVertexShader,
    fragmentShader: finishFragmentShader,
    depthTest: false,
    depthWrite: false,
  });
  const accumulatePlane = new THREE.Mesh(fullScreenPlane, accumulateMaterial);
  const finishPlane = new THREE.Mesh(fullScreenPlane, finishMaterial);
  accumulatePlane.frustumCulled = false;
  finishPlane.frustumCulled = false;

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
      const position = camera.position.clone();
      const horizontal = shot.lens.x * aperture;
      const vertical = shot.lens.y * aperture;
      camera.updateProjectionMatrix();
      camera.translateX(horizontal);
      camera.translateY(vertical);
      camera.projectionMatrix.elements[8] -=
        (horizontal * camera.projectionMatrix.elements[0]) / focus;
      camera.projectionMatrix.elements[9] -=
        (vertical * camera.projectionMatrix.elements[5]) / focus;
      camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
      camera.updateMatrixWorld();
      renderer.render(scene, camera);
      camera.position.copy(position);
      camera.updateProjectionMatrix();
      camera.updateMatrixWorld();
    },
  };

  const pixels = new Uint8Array(width * height * 4);

  function drawFrame(draw, frame, sampleCount) {
    renderer.setRenderTarget(averageTarget);
    renderer.setClearColor(0x000000, 0);
    renderer.clear();
    accumulateMaterial.uniforms.weight.value = 1 / sampleCount;
    for (let sample = 0; sample < sampleCount; sample += 1) {
      shot.lens = sampleCount === 1 ? { x: 0, y: 0 } : lensPoint(sample);
      shot.background(0x000000);
      draw(sampleTime(film, frame, sample, sampleCount), shot);
      renderer.setRenderTarget(averageTarget);
      renderer.render(accumulatePlane, flatCamera);
    }
    const finish = { ...defaultFinish, ...film.finish?.(frame / film.fps) };
    if (finish.bloom > 0) {
      bloomPass.strength = finish.bloom;
      bloomPass.radius = finish.bloomRadius;
      bloomPass.threshold = finish.bloomThreshold;
      bloomPass.render(renderer, null, averageTarget, 0, false);
    }
    const uniforms = finishMaterial.uniforms;
    for (const name of ["exposure", "aberration", "vignette", "grain", "flash"])
      uniforms[name].value = finish[name];
    uniforms.flashColor.value.set(finish.flashColor).convertLinearToSRGB();
    uniforms.frameSeed.value = frame % 997;
    renderer.setRenderTarget(null);
    renderer.clear();
    renderer.render(finishPlane, flatCamera);
    graphics.readPixels(
      0,
      0,
      width,
      height,
      graphics.RGBA,
      graphics.UNSIGNED_BYTE,
      pixels,
    );
    const failure = graphics.getError();
    if (failure !== graphics.NO_ERROR)
      throw new Error(`WebGL error ${failure} at frame ${frame}`);
    return pixels;
  }

  const debugInformation = graphics.getExtension("WEBGL_debug_renderer_info");
  const graphicsName = debugInformation
    ? graphics.getParameter(debugInformation.UNMASKED_RENDERER_WEBGL)
    : graphics.getParameter(graphics.RENDERER);
  return { shot, drawFrame, graphicsName };
}
