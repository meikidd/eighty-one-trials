import * as THREE from 'three';
import meta from '../data/atlas.json';
import { SHEETS, type ShapeBatch } from './batch';

/**
 * The sprite atlases built by tools/pack.py: up to 8 texture sheets plus, per animation, a box with a foot anchor and
 * trimmed frames placed inside it. Sizes are in atlas pixels; `scale` atlas px = 1 map px. Until every sheet has
 * loaded, animations report missing and the greybox shapes are drawn instead.
 */
export interface Anim {
  fps: number;
  w: number;
  h: number;
  ax: number;
  ay: number;
  /** [sheet, x, y, w, h, ox, oy]: where the trimmed frame sits in its sheet and inside the animation box. */
  frames: number[][];
  /** Towers' attacks: the frame in which the blow lands. */
  hit?: number;
  /** Spitting towers: where the spat water leaves the mouth in the hit frame, atlas px inside the box. */
  mouth?: [number, number];
  /** Build pads: the radii of the pad's top face, atlas px (the anchor is its centre). */
  top?: [number, number];
  /** Aiming rings: their colour, for the wash inside (the anchor is the ring's centre). */
  tint?: number;
}

export interface Frame {
  sheet: number;
  u0: number;
  v0: number;
  u1: number;
  v1: number;
  w: number;
  h: number;
  ox: number;
  oy: number;
}

interface Meta {
  scale: number;
  sheets: { image: string; width: number; height: number }[];
  anims: Record<string, Anim>;
}

const M = meta as unknown as Meta;
// pack.py writes colours as #rrggbb
for (const a of Object.values(M.anims)) {
  const tint: unknown = a.tint;
  if (typeof tint === 'string') a.tint = parseInt(tint.slice(1), 16);
}

export class Atlas {
  readonly scale = M.scale;
  private loaded: boolean[] = M.sheets.map(() => false);
  private ready = false;

  /** Load every sheet; each binds to the batch as soon as it arrives. */
  load(batch: ShapeBatch): Promise<void> {
    if (M.sheets.length > SHEETS) console.warn(`atlas has ${M.sheets.length} sheets, only ${SHEETS} can be bound`);
    return Promise.all(
      M.sheets.slice(0, SHEETS).map(
        (s, i) =>
          new Promise<void>((resolve) => {
            new THREE.TextureLoader().load(
              import.meta.env.BASE_URL + s.image,
              (tex) => {
                tex.flipY = false;
                tex.colorSpace = THREE.NoColorSpace;
                tex.minFilter = THREE.LinearMipmapLinearFilter;
                tex.magFilter = THREE.LinearFilter;
                tex.generateMipmaps = true;
                tex.needsUpdate = true;
                this.loaded[i] = true;
                this.ready = this.loaded.every(Boolean);
                (batch.uniforms as unknown as Record<string, { value: THREE.Texture | null }>)[`uTex${i}`]!.value = tex;
                resolve();
              },
              undefined,
              () => resolve(),
            );
          }),
      ),
    ).then(() => undefined);
  }

  anim(name: string): Anim | undefined {
    return this.ready ? M.anims[name] : undefined;
  }

  has(name: string): boolean {
    return !!this.anim(name);
  }

  /** Seconds one pass of the animation takes. */
  duration(name: string): number {
    const a = M.anims[name];
    return a ? a.frames.length / a.fps : 0;
  }

  /** Frame i (clamped): its sheet, UV rectangle, size and offset inside the animation box. */
  frame(a: Anim, i: number): Frame {
    const [sheet, x, y, w, h, ox, oy] = a.frames[Math.max(0, Math.min(a.frames.length - 1, i))]! as [number, number, number, number, number, number, number];
    const s = M.sheets[sheet]!;
    return { sheet, u0: x / s.width, v0: y / s.height, u1: (x + w) / s.width, v1: (y + h) / s.height, w, h, ox, oy };
  }
}

export const atlas = new Atlas();
