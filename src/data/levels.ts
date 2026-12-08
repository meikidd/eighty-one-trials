import type { Difficulty, LevelId, SpellId, Vec } from '../sim/types.ts';
import layouts from './layouts.json' with { type: 'json' };

/**
 * Levels. Routes, build pads and fire vents come from layouts.json, written by tools/layouts.py (the one place they
 * are defined, which also draws the sketch each map is painted from); the rest is balance and look.
 */
export const FIELD = { w: 36, h: 24 } as const;
export const ROAD_HALF = 0.9;
export const PAD_RADIUS = 1.15;

export interface LevelDef {
  id: LevelId;
  /** Routes for walkers; every route ends at Tang Sanzang's seat. Flyers cut straight from each route's start. */
  paths: Vec[][];
  /** Build pad centres, in pad order. */
  pads: Vec[];
  startGold: number;
  /** Multiplier on every wave's budget (balance knob per level). */
  waveScale: number;
  /** Multiplier on every demon's health (balance knob per level). */
  hpScale: number;
  /** One demon per role, in the order basic, fast, heavy, flyer, special. */
  roster: [string, string, string, string, string];
  /** Level power on the E key. */
  power: SpellId;
  /** Fire vents on the road (Flaming Mountains). */
  vents?: Vec[];
  /** Where each route's call-wave button sits (one per route, field metres): beside the road just inside the field
   *  edge it comes in by, on the side the painted map leaves clear of its cave mouth or braziers and of the pads. */
  calls: Vec[];
  /** Greybox palette. */
  ground: number;
  road: number;
}

const vecs = (pts: number[][]): Vec[] => pts.map(([x, y]) => ({ x: x!, y: y! }));
const layout = (id: LevelId) => {
  const l = layouts[id];
  return { id, paths: l.paths.map(vecs), pads: vecs(l.pads), ...(l.vents.length ? { vents: vecs(l.vents) } : {}) };
};

export const LEVELS: Record<LevelId, LevelDef> = {
  baigu: {
    ...layout('baigu'),
    startGold: 220,
    waveScale: 1,
    hpScale: 1.4,
    roster: ['skeleton', 'wolf', 'corpse', 'bonecrow', 'disguised'],
    power: 'freeze',
    calls: [{ x: 1.9, y: 9.7 }],
    ground: 0x7d7568,
    road: 0xd9cfb8,
  },
  huoyan: {
    ...layout('huoyan'),
    startGold: 260,
    waveScale: 0.85,
    hpScale: 1,
    roster: ['lavaImp', 'fox', 'oxBrute', 'firecrow', 'potThrower'],
    power: 'fan',
    calls: [{ x: 1.9, y: 11.7 }, { x: 11.9, y: 1.9 }],
    ground: 0x6e4a3a,
    road: 0xe2c49a,
  },
  pansi: {
    ...layout('pansi'),
    startGold: 400,
    waveScale: 0.75,
    hpScale: 1,
    roster: ['acolyte', 'spiderling', 'beetle', 'bug', 'sister'],
    power: 'chant',
    calls: [{ x: 1.9, y: 8.7 }, { x: 34.1, y: 8.7 }],
    ground: 0x4f5a52,
    road: 0xcfd3c4,
  },
};

export const LEVEL_ORDER: readonly LevelId[] = ['baigu', 'huoyan', 'pansi'];

export const DIFFICULTY: Record<Difficulty, { zen: number; hp: number; gold: number }> = {
  story: { zen: 30, hp: 0.7, gold: 1.2 },
  normal: { zen: 20, hp: 1.0, gold: 1.0 },
  hard: { zen: 12, hp: 1.2, gold: 0.9 },
};
