export const fullScreenVertexShader = `
varying vec2 position01;
void main() {
  position01 = uv;
  gl_Position = vec4(position.xy, 0.0, 1.0);
}`;

export const accumulateFragmentShader = `
uniform sampler2D sampleImage;
uniform float weight;
varying vec2 position01;
void main() {
  vec3 light = texture2D(sampleImage, position01).rgb;
  gl_FragColor = vec4(clamp(light, 0.0, 200.0) * weight, weight);
}`;

export const finishFragmentShader = `
uniform sampler2D averagedImage;
uniform float exposure;
uniform float aberration;
uniform float vignette;
uniform float grain;
uniform float flash;
uniform vec3 flashColor;
uniform float frameSeed;
varying vec2 position01;

float hash(vec2 point) {
  vec3 mixed = fract(vec3(point.xyx) * 0.1031);
  mixed += dot(mixed, mixed.yzx + 33.33);
  return fract((mixed.x + mixed.y) * mixed.z);
}

vec3 filmic(vec3 light) {
  return clamp((light * (2.51 * light + 0.03)) / (light * (2.43 * light + 0.59) + 0.14), 0.0, 1.0);
}

vec3 encodeSrgb(vec3 light) {
  return mix(light * 12.92, 1.055 * pow(light, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, light));
}

void main() {
  vec2 upright = vec2(position01.x, 1.0 - position01.y);
  vec2 fromCenter = upright - 0.5;
  vec2 shift = fromCenter * aberration;
  vec3 light = vec3(
    texture2D(averagedImage, upright + shift).r,
    texture2D(averagedImage, upright).g,
    texture2D(averagedImage, upright - shift).b
  );
  light *= exposure * (1.0 - vignette * smoothstep(0.1, 0.75, dot(fromCenter, fromCenter) * 1.6));
  vec3 color = encodeSrgb(filmic(light));
  color = mix(color, flashColor, flash);
  float noise = hash(gl_FragCoord.xy + frameSeed * 17.13) - 0.5;
  gl_FragColor = vec4(color + noise * (grain + 1.0 / 255.0), 1.0);
}`;
