export function renderThroughLens(renderer, scene, camera, lens, focus) {
  const position = camera.position.clone();
  camera.updateProjectionMatrix();
  camera.translateX(lens.x);
  camera.translateY(lens.y);
  camera.projectionMatrix.elements[8] -=
    (lens.x * camera.projectionMatrix.elements[0]) / focus;
  camera.projectionMatrix.elements[9] -=
    (lens.y * camera.projectionMatrix.elements[5]) / focus;
  camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
  camera.updateMatrixWorld();
  renderer.render(scene, camera);
  camera.position.copy(position);
  camera.updateProjectionMatrix();
  camera.updateMatrixWorld();
}
