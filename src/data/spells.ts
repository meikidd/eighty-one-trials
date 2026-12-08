import type { SpellId } from '../sim/types.ts';

/** Spells and level powers (docs/DESIGN.md §4). Guanyin's dew is the big one, on a long cooldown; the level powers
 *  are small, short and meant to be cast often. */
export const SPELLS = {
  /** delay: seconds from the cast until the dew lands (the renderer times its pour to it); the demons it hits stop
   *  short for `pause` seconds (bosses `bossPause`). dmg 160 kills every non-heavy demon outright, the spider
   *  sisters (110 hp, 30% magic resistance) included. */
  ganlu: { cd: 60, radius: 4, dmg: 160, delay: 0.65, pause: 5, bossPause: 2 },
  clones: { cd: 25, count: 3, hp: 40, dmg: [3, 5] as [number, number], interval: 1.0, life: 12, snap: 2.5 },
  /** 定身法 (白虎岭): every demon in the circle stands frozen, bosses for less time. */
  freeze: { cd: 12, radius: 2.5, seconds: 1.5, bossSeconds: 0.5 },
  /** 芭蕉扇 (火焰山): ground demons blown back `push` m along the road (bosses `bossPush`), fire pits put out, the
   *  vents quiet for `ventsOff` s (shorter than the cooldown, so the vents still matter). The gust carries them
   *  back over `blowSeconds`, fast at first. */
  fan: { cd: 15, push: 2, bossPush: 0.5, ventsOff: 6, blowDelay: 0.2, blowSeconds: 0.8 },
  /** 唐僧诵经 (盘丝洞): Tang Sanzang chants; every demon on the field slows by `slow` for `seconds`, every web
   *  sealing a tower dissolves, and no new web takes hold for those `seconds`. */
  chant: { cd: 15, slow: 0.4, seconds: 3 },
} as const;

/** Radius shown while aiming, in metres (0: not aimed). */
export const SPELL_AIM: Record<SpellId, number> = { ganlu: 4, clones: 1.2, freeze: 2.5, fan: 0, chant: 0 };
