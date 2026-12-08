import * as THREE from 'three';
import maps from '../data/maps.json';
import type { LevelId, Vec } from '../sim/types';
import type { ShapeBatch } from './batch';
import { FIELD } from '../data/levels';
import { mapX, mapY } from './view';

/**
 * The painted map under everything: one quad drawn before the shape batch with the same view uniforms. Levels listed
 * in maps.json (written by tools/maps.py) have one; the others keep the greybox ground and road, which the greybox
 * draws itself while `ready` is false. Each map says where on it Tang Sanzang is drawn (`seat`, field metres: the
 * middle of its painted terrace) and what it covers (`extent`, field metres, left top right bottom): the field and a
 * painted border round it (tools/map_bleed.py), so the screen round the field and under the HUD bars shows scenery.
 * The border's outer part fades into the page colour, for windows wider or taller than even that.
 */
type MapEntry = { image: string; seat: [number, number]; extent?: [number, number, number, number] };

const VERT = /* glsl */ `
precision highp float;
in vec3 position;
in vec2 uv;
uniform vec2 uCenter;
uniform float uScale;
uniform vec2 uRes;
out vec2 vUv;
void main() {
  vUv = uv;
  vec2 s = (position.xy - uCenter) * uScale;
  gl_Position = vec4(s.x * 2.0 / uRes.x, -s.y * 2.0 / uRes.y, 0.0, 1.0);
}`;

const FRAG = /* glsl */ `
precision highp float;
in vec2 vUv;
uniform sampler2D uMap;
uniform vec4 uFade; // how far in from each edge (left top right bottom, as uv) the picture fades in from the page
out vec4 outColor;
const vec3 PAGE = vec3(14.0, 17.0, 22.0) / 255.0;
void main() {
  vec4 d = vec4(vUv, 1.0 - vUv) / max(uFade, vec4(1e-4));
  float k = smoothstep(0.0, 1.0, clamp(min(min(d.x, d.y), min(d.z, d.w)), 0.0, 1.0));
  outColor = vec4(mix(PAGE, texture(uMap, vUv).rgb, k), 1.0);
}`;

/** The outer share of each border band that fades into the page. */
const FADE = 0.55;

export class MapLayer {
  readonly mesh: THREE.Mesh;
  private readonly uMap = { value: null as THREE.Texture | null };
  private readonly uFade = { value: new THREE.Vector4(0, 0, 0, 0) };
  private readonly pos: THREE.BufferAttribute;
  private level: LevelId | null = null;
  ready = false;
  /** Where Tang Sanzang sits on the showing map (only meaningful while `ready`). */
  seat: Vec = { x: 0, y: 0 };
  /** Whether the showing map has a painted border round the field. */
  bordered = false;

  constructor(batch: ShapeBatch) {
    const geo = new THREE.BufferGeometry();
    this.pos = new THREE.BufferAttribute(new Float32Array(12), 3);
    geo.setAttribute('position', this.pos);
    geo.setAttribute('uv', new THREE.BufferAttribute(new Float32Array([0, 0, 1, 0, 1, 1, 0, 1]), 2));
    geo.setIndex([0, 1, 2, 0, 2, 3]);
    geo.boundingSphere = new THREE.Sphere(new THREE.Vector3(), Infinity);
    const { uCenter, uScale, uRes } = batch.uniforms;
    const mat = new THREE.RawShaderMaterial({ vertexShader: VERT, fragmentShader: FRAG, uniforms: { uCenter, uScale, uRes, uMap: this.uMap, uFade: this.uFade }, glslVersion: THREE.GLSL3, depthTest: false, depthWrite: false, side: THREE.DoubleSide });
    this.mesh = new THREE.Mesh(geo, mat);
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = -1;
    this.mesh.visible = false;
  }

  /** Show this level's map once it has loaded (none for a level without one). */
  show(level: LevelId): void {
    if (level === this.level) return;
    this.level = level;
    this.ready = false;
    this.mesh.visible = false;
    const entry = (maps as Partial<Record<LevelId, MapEntry>>)[level];
    if (!entry) return;
    new THREE.TextureLoader().load(import.meta.env.BASE_URL + entry.image, (tex) => {
      if (this.level !== level) return tex.dispose();
      tex.flipY = false;
      tex.colorSpace = THREE.NoColorSpace;
      tex.minFilter = THREE.LinearMipmapLinearFilter;
      tex.magFilter = THREE.LinearFilter;
      tex.generateMipmaps = true;
      tex.anisotropy = 4;
      this.uMap.value?.dispose();
      this.uMap.value = tex;
      this.seat = { x: entry.seat[0], y: entry.seat[1] };
      this.bordered = entry.extent !== undefined;
      this.cover(entry.extent ?? [0, 0, FIELD.w, FIELD.h]);
      this.ready = true;
      this.mesh.visible = true;
    });
  }

  /** Lay the quad over this extent (field metres) and fade the part of it outside the field. */
  private cover([l, t, r, b]: [number, number, number, number]): void {
    const x0 = mapX(l);
    const x1 = mapX(r);
    const y0 = mapY(t);
    const y1 = mapY(b);
    this.pos.array.set([x0, y0, 0, x1, y0, 0, x1, y1, 0, x0, y1, 0]);
    this.pos.needsUpdate = true;
    const w = r - l;
    const h = b - t;
    this.uFade.value.set((FADE * -l) / w, (FADE * -t) / h, (FADE * (r - FIELD.w)) / w, (FADE * (b - FIELD.h)) / h);
  }
}
