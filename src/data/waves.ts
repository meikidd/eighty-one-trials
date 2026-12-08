import { Rng } from '../core/rng.ts';
import { enemyDef, type Role } from './enemies.ts';
import type { LevelDef } from './levels.ts';

/** Wave rules (docs/DESIGN.md §6). */
export const WAVES = {
  count: 15,
  /** Budget of wave n = base * growth^(n-1), in enemy cost units (one skeleton = 1). */
  base: 7,
  growth: 1.16,
  /** Seconds between the last spawn of a wave and the next wave starting on its own. */
  gap: 6,
  /** Gold per second left on the clock when a wave is called early. */
  earlyBonus: 2,
  groupSpacing: 1.3,
  inGroupSpacing: 0.35,
} as const;

const ROLE_ORDER: Role[] = ['basic', 'fast', 'heavy', 'flyer', 'special'];
const ROLE_WEIGHT: Record<Role, number> = { basic: 4, fast: 2, heavy: 1.5, flyer: 1.5, special: 1.5, boss: 0 };
const ROLE_FROM_WAVE: Record<Role, number> = { basic: 1, fast: 1, heavy: 4, flyer: 4, special: 6, boss: 99 };

export interface Spawn {
  /** Seconds after the wave starts. */
  t: number;
  kind: string;
  path: number;
}

export interface WaveDef {
  spawns: Spawn[];
  /** Boss or event in this wave, for the HUD. */
  boss?: string;
}

/** Boss and event waves per level: wave number -> extra spawns and the share of the normal budget kept. */
const SPECIAL: Record<string, Record<number, { extra: string[]; budget: number }>> = {
  baigu: { 5: { extra: ['baigu1'], budget: 0.6 }, 10: { extra: ['baigu2'], budget: 0.6 }, 15: { extra: ['baigu3'], budget: 0.5 } },
  huoyan: { 8: { extra: ['ironFan'], budget: 0.6 }, 15: { extra: ['bull'], budget: 0.5 } },
  pansi: { 8: { extra: ['sister', 'sister', 'sister', 'sister', 'sister', 'sister', 'sister'], budget: 0.4 }, 15: { extra: ['centipede'], budget: 0.5 } },
};

export function buildWaves(level: LevelDef, seed = 1): WaveDef[] {
  const rng = new Rng(seed * 7919 + level.id.length);
  const waves: WaveDef[] = [];
  let pathTurn = 0;
  for (let n = 1; n <= WAVES.count; n++) {
    const special = SPECIAL[level.id]?.[n];
    let budget = WAVES.base * level.waveScale * Math.pow(WAVES.growth, n - 1) * (special ? special.budget : 1);
    const roles = ROLE_ORDER.filter((r) => n >= ROLE_FROM_WAVE[r]);
    const groups: string[][] = [];
    let guard = 0;
    while (budget > 0.25 && guard++ < 200) {
      const total = roles.reduce((s, r) => s + ROLE_WEIGHT[r], 0);
      let pick = rng.next() * total;
      let role: Role = roles[0]!;
      for (const r of roles) {
        pick -= ROLE_WEIGHT[r];
        if (pick <= 0) {
          role = r;
          break;
        }
      }
      const kind = level.roster[ROLE_ORDER.indexOf(role)]!;
      const def = enemyDef(kind);
      let count = def.group ? rng.int(def.group[0], def.group[1]) : 1;
      count = Math.max(1, Math.min(count, Math.floor(budget / def.cost)));
      if (def.cost * count > budget + 0.5) {
        if (role === 'basic') break;
        continue;
      }
      budget -= def.cost * count;
      groups.push(Array.from({ length: count }, () => kind));
    }
    const spawns: Spawn[] = [];
    let t = 0;
    const bossAt = Math.floor(groups.length / 2);
    groups.forEach((g, i) => {
      if (special && i === bossAt) {
        for (const kind of special.extra) {
          spawns.push({ t, kind, path: pathTurn++ % level.paths.length });
          t += special.extra.length > 1 ? 0.9 : 0;
        }
        t += WAVES.groupSpacing;
      }
      const path = pathTurn++ % level.paths.length;
      for (const kind of g) {
        spawns.push({ t, kind, path });
        t += WAVES.inGroupSpacing;
      }
      t += WAVES.groupSpacing;
    });
    if (special && groups.length === 0) for (const kind of special.extra) spawns.push({ t: 0, kind, path: 0 });
    waves.push({ spawns, boss: special ? special.extra[0] : undefined });
  }
  return waves;
}
