/** Demon numbers (docs/DESIGN.md §5). Speed is metres per second; armor and mres are damage reduction 0..0.8. */
export type Role = 'basic' | 'fast' | 'heavy' | 'flyer' | 'special' | 'boss';
export type Trait =
  | 'disguise' // untargetable until revealed
  | 'lavaPit' // leaves a burning patch that hurts soldiers
  | 'dodge' // 20% chance to dodge physical hits
  | 'pot' // throws fire pots at soldiers from range
  | 'web' // webs the nearest tower shut
  | 'baiguFlee' // White Bone Lady disguise: flees when beaten, summoning skeletons
  | 'baiguShift' // her last disguise: turns into the true form when beaten
  | 'fan' // Princess Iron Fan: blows soldiers back, stuns towers
  | 'bullShift' // Bull Demon King: becomes the white bull at half health
  | 'charge' // white bull: can't be held, knocks soldiers aside
  | 'goldLight'; // Hundred-Eyed Lord: stuns towers in front, summons spider sisters at half health

export interface EnemyDef {
  id: string;
  role: Role;
  hp: number;
  speed: number;
  armor: number;
  mres: number;
  bounty: number;
  /** Melee damage per hit against soldiers, and seconds between hits. */
  atk: number;
  atkInterval: number;
  /** Wave budget units one of these costs. */
  cost: number;
  /** Spawned in groups of this many. */
  group?: [number, number];
  flying?: boolean;
  /** Zen lost when it reaches Tang Sanzang. */
  leak: number;
  radius: number;
  trait?: Trait;
  /** For shape-shifting bosses: the def it becomes. */
  next?: string;
  /** Greybox colour. */
  color: number;
}

const E = (d: Omit<EnemyDef, 'leak' | 'radius'> & Partial<Pick<EnemyDef, 'leak' | 'radius'>>): EnemyDef => ({ leak: 1, radius: 0.32, ...d });

export const ENEMIES: Record<string, EnemyDef> = Object.fromEntries(
  [
    // 白虎岭
    E({ id: 'skeleton', role: 'basic', hp: 40, speed: 1.0, armor: 0, mres: 0, bounty: 7, atk: 4, atkInterval: 1.0, cost: 1, color: 0xd8d2c0 }),
    E({ id: 'wolf', role: 'fast', hp: 28, speed: 1.9, armor: 0, mres: 0, bounty: 7, atk: 3, atkInterval: 0.8, cost: 0.8, group: [3, 4], color: 0x8a8f96, radius: 0.28 }),
    E({ id: 'corpse', role: 'heavy', hp: 160, speed: 0.7, armor: 0.5, mres: 0, bounty: 21, atk: 12, atkInterval: 1.2, cost: 4, color: 0x6b5a4a, radius: 0.45 }),
    E({ id: 'bonecrow', role: 'flyer', hp: 30, speed: 1.4, armor: 0, mres: 0, bounty: 8, atk: 0, atkInterval: 1, cost: 1.2, group: [2, 3], flying: true, color: 0x2a2a30, radius: 0.26 }),
    E({ id: 'disguised', role: 'special', hp: 70, speed: 0.9, armor: 0, mres: 0.3, bounty: 14, atk: 6, atkInterval: 1.0, cost: 2.5, trait: 'disguise', color: 0xb9c6cf }),
    E({ id: 'baigu1', role: 'boss', hp: 400, speed: 0.6, armor: 0.2, mres: 0.2, bounty: 50, atk: 20, atkInterval: 1.2, cost: 0, leak: 3, radius: 0.45, trait: 'baiguFlee', color: 0xe6ecf2 }),
    E({ id: 'baigu2', role: 'boss', hp: 400, speed: 0.6, armor: 0.2, mres: 0.2, bounty: 50, atk: 20, atkInterval: 1.2, cost: 0, leak: 3, radius: 0.45, trait: 'baiguFlee', color: 0xe6ecf2 }),
    E({ id: 'baigu3', role: 'boss', hp: 280, speed: 0.6, armor: 0.2, mres: 0.2, bounty: 50, atk: 20, atkInterval: 1.2, cost: 0, leak: 5, radius: 0.45, trait: 'baiguShift', next: 'baiguTrue', color: 0xe6ecf2 }),
    E({ id: 'baiguTrue', role: 'boss', hp: 420, speed: 0.7, armor: 0.2, mres: 0.2, bounty: 150, atk: 25, atkInterval: 1.2, cost: 0, leak: 5, radius: 0.6, color: 0xf4f7fb }),
    // 火焰山
    E({ id: 'lavaImp', role: 'basic', hp: 60, speed: 1.0, armor: 0, mres: 0.2, bounty: 8, atk: 5, atkInterval: 1.0, cost: 1.3, trait: 'lavaPit', color: 0x3a2a26 }),
    E({ id: 'fox', role: 'fast', hp: 45, speed: 2.0, armor: 0, mres: 0, bounty: 8, atk: 4, atkInterval: 0.8, cost: 1, group: [2, 3], trait: 'dodge', color: 0xd9702c, radius: 0.28 }),
    E({ id: 'oxBrute', role: 'heavy', hp: 260, speed: 0.7, armor: 0.4, mres: 0, bounty: 25, atk: 14, atkInterval: 1.2, cost: 5, color: 0x5a4636, radius: 0.48 }),
    E({ id: 'firecrow', role: 'flyer', hp: 45, speed: 1.5, armor: 0, mres: 0.3, bounty: 10, atk: 0, atkInterval: 1, cost: 1.5, group: [2, 3], flying: true, color: 0xc0392b, radius: 0.26 }),
    E({ id: 'potThrower', role: 'special', hp: 70, speed: 0.8, armor: 0, mres: 0.2, bounty: 13, atk: 4, atkInterval: 1.0, cost: 2.5, trait: 'pot', color: 0x7d5a3c }),
    E({ id: 'ironFan', role: 'boss', hp: 650, speed: 0.8, armor: 0.2, mres: 0.3, bounty: 80, atk: 18, atkInterval: 1.2, cost: 0, leak: 3, radius: 0.45, trait: 'fan', color: 0xb8322a }),
    E({ id: 'bull', role: 'boss', hp: 1260, speed: 0.6, armor: 0.3, mres: 0.2, bounty: 200, atk: 25, atkInterval: 1.3, cost: 0, leak: 5, radius: 0.65, trait: 'bullShift', next: 'whiteBull', color: 0x2b2420 }),
    E({ id: 'whiteBull', role: 'boss', hp: 1260, speed: 0.96, armor: 0.5, mres: 0.2, bounty: 200, atk: 25, atkInterval: 1.3, cost: 0, leak: 5, radius: 0.75, trait: 'charge', color: 0xf2eee6 }),
    // 盘丝洞
    E({ id: 'acolyte', role: 'basic', hp: 50, speed: 1.0, armor: 0, mres: 0.2, bounty: 7, atk: 4, atkInterval: 1.0, cost: 1.1, color: 0xc9a23a }),
    E({ id: 'spiderling', role: 'fast', hp: 18, speed: 2.2, armor: 0, mres: 0, bounty: 4, atk: 2, atkInterval: 0.8, cost: 0.5, group: [6, 10], color: 0x9a8fa8, radius: 0.2 }),
    E({ id: 'bug', role: 'flyer', hp: 40, speed: 1.6, armor: 0, mres: 0, bounty: 8, atk: 0, atkInterval: 1, cost: 1.2, group: [2, 3], flying: true, color: 0x7fa04a, radius: 0.26 }),
    E({ id: 'beetle', role: 'heavy', hp: 300, speed: 0.6, armor: 0.6, mres: 0, bounty: 28, atk: 12, atkInterval: 1.2, cost: 5, color: 0x3c3a5c, radius: 0.48 }),
    E({ id: 'sister', role: 'special', hp: 110, speed: 0.9, armor: 0, mres: 0.3, bounty: 17, atk: 8, atkInterval: 1.0, cost: 3, trait: 'web', color: 0x9d86b8 }),
    E({ id: 'centipede', role: 'boss', hp: 1820, speed: 0.55, armor: 0.3, mres: 0.3, bounty: 250, atk: 30, atkInterval: 1.3, cost: 0, leak: 5, radius: 0.7, trait: 'goldLight', color: 0xd4a52a }),
  ].map((d) => [d.id, d]),
);

export function enemyDef(id: string): EnemyDef {
  const d = ENEMIES[id];
  if (!d) throw new Error(`unknown enemy ${id}`);
  return d;
}
