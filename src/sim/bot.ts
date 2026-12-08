import { Rng } from '../core/rng.ts';
import { SPELLS } from '../data/spells.ts';
import { TOWER_KINDS, towerCost } from '../data/towers.ts';
import type { Cmd, Game } from './game.ts';
import { roadSamples } from './pads.ts';
import type { TowerKind } from './types.ts';

/**
 * Scripted players for balancing (tools/sim/balance.ts) and for watching the game play itself (?bot=good).
 * - good: builds a mixed defence on the best pads, upgrades, uses spells well, calls waves early when the field is clear.
 * - average: builds random towers on random pads, rarely upgrades, never casts.
 * - idle: only starts the first wave.
 */
export type Strategy = 'good' | 'average' | 'idle';

const GOOD_ORDER: TowerKind[] = ['wukong', 'bajie', 'shaseng', 'wukong', 'dragon', 'shaseng', 'bajie', 'dragon', 'wukong', 'shaseng', 'dragon', 'bajie', 'wukong', 'shaseng'];

export class Bot {
  private readonly rng: Rng;
  private readonly padOrder: number[];
  private actions = 0;
  private nextThink = 0;

  private readonly game: Game;
  readonly strategy: Strategy;

  constructor(game: Game, strategy: Strategy, seed = 1) {
    this.game = game;
    this.strategy = strategy;
    this.rng = new Rng(seed * 31 + 7);
    // Greedy by marginal coverage: each next pad is the one that covers the most road not yet covered (counting
    // road already covered once at half weight), so defences spread over every route instead of piling up.
    const samples = roadSamples(game.paths);
    const covered = new Array<number>(samples.length).fill(0);
    const left = game.pads.map((_, i) => i);
    this.padOrder = [];
    while (left.length) {
      let best = 0;
      let bestScore = -1;
      left.forEach((pi, k) => {
        const p = game.pads[pi]!;
        let sc = 0;
        samples.forEach((q, j) => {
          if (Math.hypot(q.x - p.x, q.y - p.y) <= 3.4) sc += covered[j]! === 0 ? 1 : covered[j]! === 1 ? 0.5 : 0.1;
        });
        if (sc > bestScore) {
          bestScore = sc;
          best = k;
        }
      });
      const pi = left.splice(best, 1)[0]!;
      const p = game.pads[pi]!;
      samples.forEach((q, j) => {
        if (Math.hypot(q.x - p.x, q.y - p.y) <= 3.4) covered[j]!++;
      });
      this.padOrder.push(pi);
    }
  }

  /** Called every step; thinks twice a second. */
  think(): Cmd[] {
    const g = this.game;
    if (g.result !== 'playing' || g.time < this.nextThink) return [];
    this.nextThink = g.time + 0.5;
    if (this.strategy === 'idle') return g.wave === 0 ? [{ t: 'call' }] : [];
    const out = this.strategy === 'good' ? this.good() : this.average();
    if (g.wave === 0 && (this.strategy !== 'good' || g.towers.length >= 2)) out.push({ t: 'call' });
    return out;
  }

  private freePads(): number[] {
    return this.padOrder.filter((i) => !this.game.towerAt(i));
  }

  private good(): Cmd[] {
    const g = this.game;
    const out: Cmd[] = [];
    const free = this.freePads();
    const nextKind = GOOD_ORDER[g.towers.length % GOOD_ORDER.length]!;
    // Build a core of 6, then bring the best-placed towers up a tier at a time, adding a tower between upgrades.
    const rank = (pad: number) => this.padOrder.indexOf(pad);
    const upgradable = g.towers.filter((t) => t.tier < 2).sort((a, b) => a.tier - b.tier || rank(a.pad) - rank(b.pad));
    const minTier = Math.min(...g.towers.map((t) => t.tier));
    const wantBuild = free.length > 0 && (g.towers.length < 6 || upgradable.length === 0 || (minTier >= 1 && this.actions % 3 === 0));
    if (wantBuild) {
      if (g.gold >= towerCost(nextKind, 0)) {
        out.push({ t: 'build', pad: free[0]!, kind: nextKind });
        this.actions++;
      }
    } else if (upgradable[0]) {
      const t = upgradable[0];
      if (g.gold >= towerCost(t.kind, t.tier + 1)) {
        out.push({ t: 'upgrade', tower: t.id });
        this.actions++;
      }
    }
    // spells
    const alive = g.enemies.filter((e) => e.alive && e.revealed);
    if (g.spellAvailable('ganlu')) {
      let best = { n: 0, x: 0, y: 0 };
      for (const e of alive) {
        if (e.def.flying) continue;
        let n = 0;
        for (const o of alive) if (Math.hypot(o.x - e.x, o.y - e.y) <= SPELLS.ganlu.radius) n += o.def.role === 'boss' ? 4 : 1;
        if (n > best.n) best = { n, x: e.x, y: e.y };
      }
      if (best.n >= 7) out.push({ t: 'cast', spell: 'ganlu', x: best.x, y: best.y });
    }
    const front = alive.filter((e) => !e.def.flying).sort((a, b) => g.remaining(a) - g.remaining(b))[0];
    if (front && g.spellAvailable('clones') && g.remaining(front) < 12) {
      const q = front.path.at(front.d + 1.5);
      out.push({ t: 'cast', spell: 'clones', x: q.x, y: q.y });
    }
    const p = g.level.power;
    if (g.spellAvailable(p)) {
      if (p === 'freeze') {
        // freeze the biggest knot of demons in the last third of the road, or a boss about to break through
        let best = { n: 0, x: 0, y: 0 };
        for (const e of alive) {
          if (g.remaining(e) > e.path.length * 0.4) continue;
          let n = 0;
          for (const o of alive) if (Math.hypot(o.x - e.x, o.y - e.y) <= SPELLS.freeze.radius) n += o.def.role === 'boss' ? 3 : 1;
          if (n > best.n) best = { n, x: e.x, y: e.y };
        }
        if (best.n >= 2) out.push({ t: 'cast', spell: p, x: best.x, y: best.y });
      } else if (p === 'fan') {
        if (alive.filter((e) => !e.def.flying && g.remaining(e) < 8).length >= 2) out.push({ t: 'cast', spell: p, x: 0, y: 0 });
      } else if (p === 'chant') {
        if (alive.filter((e) => g.remaining(e) < 12).length >= 3 || g.towers.some((t) => t.webbed)) out.push({ t: 'cast', spell: p, x: 0, y: 0 });
      }
    }
    if (g.wave > 0 && g.enemies.length === 0 && g.canCall()) out.push({ t: 'call' });
    return out;
  }

  private average(): Cmd[] {
    const g = this.game;
    const free = this.freePads();
    if (this.rng.next() < 0.25 && g.towers.length >= 3) {
      const t = g.towers.filter((x) => x.tier < 1)[0];
      if (t && g.gold >= towerCost(t.kind, t.tier + 1)) return [{ t: 'upgrade', tower: t.id }];
      return [];
    }
    if (!free.length) return [];
    const kind = this.rng.pick(TOWER_KINDS);
    if (g.gold < towerCost(kind, 0) + 30) return [];
    return [{ t: 'build', pad: this.rng.pick(free), kind }];
  }
}

/** Play a whole level headless. */
export function playOut(game: Game, strategy: Strategy, seed = 1, maxSeconds = 3600): Game {
  const bot = new Bot(game, strategy, seed);
  while (game.result === 'playing' && game.time < maxSeconds) {
    for (const c of bot.think()) game.command(c);
    game.step();
  }
  return game;
}
