/** Shared plain-data types for the simulation. World units are metres on the ground plane, x to the right, y away from the camera. */
export interface Vec {
  x: number;
  y: number;
}

export type TowerKind = 'wukong' | 'bajie' | 'shaseng' | 'dragon';
export type DamageType = 'phys' | 'magic' | 'true';
export type SpellId = 'ganlu' | 'clones' | 'freeze' | 'fan' | 'chant';
export type LevelId = 'baigu' | 'huoyan' | 'pansi';
export type Difficulty = 'story' | 'normal' | 'hard';

export const dist = (a: Vec, b: Vec): number => Math.hypot(a.x - b.x, a.y - b.y);
