import type { TowerKind } from '../sim/types.ts';

/** Tower numbers (docs/DESIGN.md §3). Index 0..2 is the tier; `cost` is the price of that tier (build, then each upgrade). */
export interface ShooterTier {
  cost: number;
  dmg: number;
  interval: number;
  range: number;
}

export const WUKONG = {
  air: true,
  tiers: [
    { cost: 70, dmg: 8, interval: 0.6, range: 3.4 },
    { cost: 100, dmg: 14, interval: 0.55, range: 3.7 },
    { cost: 150, dmg: 24, interval: 0.5, range: 4.0 },
  ] as ShooterTier[],
  /** Tier 3: every Nth strike also hits this many other demons in range. */
  cloneEvery: 6,
  cloneTargets: 3,
} as const;

export interface SoldierStats {
  hp: number;
  dmg: [number, number];
  interval: number;
  hero: boolean;
}

export const BAJIE = {
  tiers: [
    { cost: 70, soldiers: [{ hp: 140, dmg: [6, 10], interval: 1.1, hero: true }] },
    { cost: 110, soldiers: [{ hp: 200, dmg: [8, 13], interval: 1.1, hero: true }, { hp: 70, dmg: [3, 5], interval: 1.0, hero: false }] },
    {
      cost: 160,
      soldiers: [
        { hp: 260, dmg: [12, 18], interval: 1.1, hero: true },
        { hp: 90, dmg: [4, 7], interval: 1.0, hero: false },
        { hp: 90, dmg: [4, 7], interval: 1.0, hero: false },
      ],
    },
  ] as { cost: number; soldiers: SoldierStats[] }[],
  /** Tier 3 rake sweep: the hero's strike hits every demon held within this radius. */
  sweepRadius: 1.0,
  rallyRange: 2.8,
  respawn: 10,
  /** Soldiers pick fights with demons this close to their post. */
  engageRadius: 2.0,
  speed: 2.0,
  regenPerSec: 0.05,
} as const;

export const SHASENG = {
  air: false,
  tiers: [
    { cost: 90, dmg: 18, interval: 2.2, range: 3.0, splash: 1.2, sandSlow: 0 },
    { cost: 130, dmg: 30, interval: 2.1, range: 3.3, splash: 1.4, sandSlow: 0.3 },
    { cost: 190, dmg: 48, interval: 2.0, range: 3.6, splash: 1.6, sandSlow: 0.45 },
  ],
  flight: 0.6,
  sandSeconds: 2,
} as const;

export const DRAGON = {
  air: true,
  tiers: [
    { cost: 100, dmg: 14, interval: 1.4, range: 3.2, bounces: 2 },
    { cost: 140, dmg: 22, interval: 1.3, range: 3.5, bounces: 3 },
    { cost: 210, dmg: 34, interval: 1.2, range: 3.8, bounces: 4 },
  ],
  bounceRadius: 2.2,
  falloff: 0.7,
  slow: 0.2,
  slowSeconds: 1,
} as const;

export const TOWER_KINDS: readonly TowerKind[] = ['wukong', 'bajie', 'shaseng', 'dragon'];

export function towerCost(kind: TowerKind, tier: number): number {
  const t = { wukong: WUKONG, bajie: BAJIE, shaseng: SHASENG, dragon: DRAGON }[kind].tiers[tier];
  return t ? t.cost : Infinity;
}

export function towerRange(kind: TowerKind, tier: number): number {
  if (kind === 'bajie') return BAJIE.rallyRange;
  return { wukong: WUKONG, shaseng: SHASENG, dragon: DRAGON }[kind].tiers[tier]!.range;
}

/** Seconds between attacks (Bajie's soldiers fight on their own clock: 0). */
export function towerInterval(kind: TowerKind, tier: number): number {
  if (kind === 'bajie') return 0;
  return { wukong: WUKONG, shaseng: SHASENG, dragon: DRAGON }[kind].tiers[tier]!.interval;
}

export const SELL_REFUND = 0.7;
