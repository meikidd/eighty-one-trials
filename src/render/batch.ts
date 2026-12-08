import * as THREE from 'three';

/**
 * One draw call for flat shapes in map pixels: rectangles, soft-edged discs/ellipses, rings and glows, each with an RGBA
 * colour. P2 draws the whole greybox with it; P3 adds a textured sprite path beside it.
 */
const VERT = /* glsl */ `
precision highp float;
in vec2 position;
in vec2 aUv;
in vec4 aColor;
in float aShape;
uniform vec2 uCenter;
uniform float uScale;
uniform vec2 uRes;
out vec2 vUv;
out vec4 vColor;
out float vShape;
void main() {
  vUv = aUv;
  vColor = aColor;
  vShape = aShape;
  vec2 s = (position - uCenter) * uScale;
  gl_Position = vec4(s.x * 2.0 / uRes.x, -s.y * 2.0 / uRes.y, 0.0, 1.0);
}`;

const FRAG = /* glsl */ `
precision highp float;
in vec2 vUv;
in vec4 vColor;
in float vShape;
uniform sampler2D uTex0;
uniform sampler2D uTex1;
uniform sampler2D uTex2;
uniform sampler2D uTex3;
uniform sampler2D uTex4;
uniform sampler2D uTex5;
uniform sampler2D uTex6;
uniform sampler2D uTex7;
out vec4 outColor;
vec4 sheet(int i, vec2 uv) {
  if (i == 0) return texture(uTex0, uv);
  if (i == 1) return texture(uTex1, uv);
  if (i == 2) return texture(uTex2, uv);
  if (i == 3) return texture(uTex3, uv);
  if (i == 4) return texture(uTex4, uv);
  if (i == 5) return texture(uTex5, uv);
  if (i == 6) return texture(uTex6, uv);
  return texture(uTex7, uv);
}
void main() {
  if (vShape > 9.5) {
    // sprite: shape 10+sheet, or 30+sheet with a white hit flash of strength vColor.r; vColor.a is the alpha
    int s = int(vShape + 0.5);
    bool flash = s >= 30;
    vec4 tex = sheet(flash ? s - 30 : s - 10, vUv);
    vec3 rgb = flash ? mix(tex.rgb, vec3(1.0), vColor.r) : tex.rgb;
    outColor = vec4(rgb, tex.a * vColor.a);
    if (outColor.a < 0.02) discard;
    return;
  }
  float a = 1.0;
  if (vShape > 2.5) {
    // glow: bright centre fading smoothly to nothing at the edge
    float g = max(0.0, 1.0 - length(vUv));
    a = g * g;
  } else if (vShape > 0.5) {
    float d = length(vUv);
    float fw = max(fwidth(d), 1e-4) * 1.2;
    a = 1.0 - smoothstep(1.0 - fw, 1.0, d);
    if (vShape > 1.5) a *= smoothstep(0.8 - fw, 0.8, d);
  }
  outColor = vec4(vColor.rgb, vColor.a * a);
  if (outColor.a < 0.003) discard;
}`;

export const RECT = 0;
export const DISC = 1;
export const RING = 2;
export const GLOW = 3;
export const SHEETS = 8;

export class ShapeBatch {
  readonly mesh: THREE.Mesh;
  readonly uniforms = { uCenter: { value: new THREE.Vector2() }, uScale: { value: 1 }, uRes: { value: new THREE.Vector2(1, 1) }, uTex0: { value: null as THREE.Texture | null }, uTex1: { value: null as THREE.Texture | null }, uTex2: { value: null as THREE.Texture | null }, uTex3: { value: null as THREE.Texture | null }, uTex4: { value: null as THREE.Texture | null }, uTex5: { value: null as THREE.Texture | null }, uTex6: { value: null as THREE.Texture | null }, uTex7: { value: null as THREE.Texture | null } };
  private readonly cap: number;
  private readonly pos: Float32Array;
  private readonly uv: Float32Array;
  private readonly col: Float32Array;
  private readonly shp: Float32Array;
  private readonly geo: THREE.BufferGeometry;
  private n = 0;

  constructor(cap = 8192) {
    this.cap = cap;
    this.pos = new Float32Array(cap * 8);
    this.uv = new Float32Array(cap * 8);
    this.col = new Float32Array(cap * 16);
    this.shp = new Float32Array(cap * 4);
    const idx = new Uint32Array(cap * 6);
    for (let i = 0; i < cap; i++) idx.set([i * 4, i * 4 + 1, i * 4 + 2, i * 4, i * 4 + 2, i * 4 + 3], i * 6);
    this.geo = new THREE.BufferGeometry();
    this.geo.setIndex(new THREE.BufferAttribute(idx, 1));
    const attr = (a: Float32Array, size: number) => new THREE.BufferAttribute(a, size).setUsage(THREE.DynamicDrawUsage);
    this.geo.setAttribute('position', attr(this.pos, 2));
    this.geo.setAttribute('aUv', attr(this.uv, 2));
    this.geo.setAttribute('aColor', attr(this.col, 4));
    this.geo.setAttribute('aShape', attr(this.shp, 1));
    // positions are 2D map pixels; give three a fixed bound so it never tries to compute one from them
    this.geo.boundingSphere = new THREE.Sphere(new THREE.Vector3(), Infinity);
    const mat = new THREE.RawShaderMaterial({ vertexShader: VERT, fragmentShader: FRAG, uniforms: this.uniforms, glslVersion: THREE.GLSL3, transparent: true, depthTest: false, depthWrite: false, side: THREE.DoubleSide });
    this.mesh = new THREE.Mesh(this.geo, mat);
    this.mesh.frustumCulled = false;
  }

  begin(): void {
    this.n = 0;
  }

  /** Arbitrary quad, corners in order. */
  quad(x0: number, y0: number, x1: number, y1: number, x2: number, y2: number, x3: number, y3: number, color: number, alpha: number, shape: number): void {
    if (this.n >= this.cap) return;
    const i = this.n++;
    this.pos.set([x0, y0, x1, y1, x2, y2, x3, y3], i * 8);
    this.uv.set([-1, -1, 1, -1, 1, 1, -1, 1], i * 8);
    const r = ((color >> 16) & 255) / 255;
    const g = ((color >> 8) & 255) / 255;
    const b = (color & 255) / 255;
    for (let k = 0; k < 4; k++) this.col.set([r, g, b, alpha], i * 16 + k * 4);
    this.shp.fill(shape, i * 4, i * 4 + 4);
  }

  /** Atlas sprite from sheet `sheet`: (x, y) is the top-left in map px; u/v in 0..1 (u0 > u1 mirrors it). */
  sprite(sheet: number, x: number, y: number, w: number, h: number, u0: number, v0: number, u1: number, v1: number, alpha = 1, flash = 0): void {
    if (this.n >= this.cap) return;
    const i = this.n++;
    this.pos.set([x, y, x + w, y, x + w, y + h, x, y + h], i * 8);
    this.uv.set([u0, v0, u1, v0, u1, v1, u0, v1], i * 8);
    for (let k = 0; k < 4; k++) this.col.set([flash, 1, 1, alpha], i * 16 + k * 4);
    this.shp.fill((flash > 0 ? 30 : 10) + sheet, i * 4, i * 4 + 4);
  }

  /** Atlas sprite stretched over an arbitrary quad (corners in order: top-left, top-right, bottom-right, bottom-left of
   *  the image), e.g. laid along a line between two points. */
  spriteQuad(sheet: number, x0: number, y0: number, x1: number, y1: number, x2: number, y2: number, x3: number, y3: number, u0: number, v0: number, u1: number, v1: number, alpha = 1): void {
    if (this.n >= this.cap) return;
    const i = this.n++;
    this.pos.set([x0, y0, x1, y1, x2, y2, x3, y3], i * 8);
    this.uv.set([u0, v0, u1, v0, u1, v1, u0, v1], i * 8);
    for (let k = 0; k < 4; k++) this.col.set([0, 1, 1, alpha], i * 16 + k * 4);
    this.shp.fill(10 + sheet, i * 4, i * 4 + 4);
  }

  rect(x: number, y: number, w: number, h: number, color: number, alpha = 1): void {
    this.quad(x, y, x + w, y, x + w, y + h, x, y + h, color, alpha, RECT);
  }

  ellipse(cx: number, cy: number, rx: number, ry: number, color: number, alpha = 1, shape = DISC): void {
    this.quad(cx - rx, cy - ry, cx + rx, cy - ry, cx + rx, cy + ry, cx - rx, cy + ry, color, alpha, shape);
  }

  line(x1: number, y1: number, x2: number, y2: number, width: number, color: number, alpha = 1): void {
    const dx = x2 - x1;
    const dy = y2 - y1;
    const l = Math.hypot(dx, dy) || 1;
    const nx = (-dy / l) * width * 0.5;
    const ny = (dx / l) * width * 0.5;
    this.quad(x1 + nx, y1 + ny, x2 + nx, y2 + ny, x2 - nx, y2 - ny, x1 - nx, y1 - ny, color, alpha, RECT);
  }

  end(): void {
    const n = this.n;
    for (const name of ['position', 'aUv', 'aColor', 'aShape']) this.geo.getAttribute(name).needsUpdate = true;
    this.geo.setDrawRange(0, n * 6);
  }
}
