import { describe, expect, it } from 'vitest';
import { LEVEL_ORDER, PAD_RADIUS, ROAD_HALF } from '../data/levels.ts';
import { SPELLS } from '../data/spells.ts';
import { DRAGON, towerCost, WUKONG } from '../data/towers.ts';
import { playOut } from './bot.ts';
import { DT, Game, type Enemy } from './game.ts';
import { roadDistance } from './pads.ts';
import { Path } from './path.ts';

/** A demon put straight on the road (Game.spawn is private: tests reach in). */
const spawn = (g: Game, kind: string, path: number, d: number): Enemy =>
  (g as unknown as { spawn(kind: string, path: number, d: number): Enemy }).spawn(kind, path, d);

/** A spider sister on the road beside this tower, too tough to die while a test watches her. */
const sisterBy = (g: Game, tower: { x: number; y: number }): Enemy => {
  const near = g.paths.map((p, i) => ({ i, n: p.nearest(tower) })).sort((a, b) => a.n.dist - b.n.dist)[0]!;
  const e = spawn(g, 'sister', near.i, near.n.d);
  e.hp = e.maxHp = 1e6;
  return e;
};

describe('Path', () => {
  const p = new Path([{ x: 0, y: 0 }, { x: 3, y: 0 }, { x: 3, y: 4 }]);
  it('measures and walks the polyline', () => {
    expect(p.length).toBe(7);
    expect(p.at(5)).toMatchObject({ x: 3, y: 2, dx: 0, dy: 1 });
    expect(p.at(99)).toMatchObject({ x: 3, y: 4 });
  });
  it('finds the nearest point', () => {
    const n = p.nearest({ x: 1, y: 2 });
    expect(n.dist).toBeCloseTo(2);
    expect(n.d).toBeCloseTo(1);
  });
});

describe('levels', () => {
  for (const id of LEVEL_ORDER) {
    it(`${id}: pads sit beside the road, apart from each other`, () => {
      const g = new Game(id);
      expect(g.pads.length).toBeGreaterThanOrEqual(12);
      for (const [i, p] of g.pads.entries()) {
        expect(roadDistance(p, g.paths)).toBeGreaterThanOrEqual(ROAD_HALF + PAD_RADIUS);
        for (const q of g.pads.slice(i + 1)) expect(Math.hypot(p.x - q.x, p.y - q.y)).toBeGreaterThan(PAD_RADIUS * 2);
      }
      expect(g.waves.length).toBe(15);
      expect(g.waves.every((w) => w.spawns.length > 0)).toBe(true);
    });
  }
});

describe('Game', () => {
  it('is deterministic for a seed', () => {
    const a = playOut(new Game('huoyan', 'normal', 7), 'good', 7);
    const b = playOut(new Game('huoyan', 'normal', 7), 'good', 7);
    expect([a.result, a.zen, a.gold, a.tick]).toEqual([b.result, b.zen, b.gold, b.tick]);
  });

  it('builds, upgrades and sells with the right money', () => {
    const g = new Game('baigu');
    const gold = g.gold;
    g.command({ t: 'build', pad: 0, kind: 'wukong' });
    g.step();
    expect(g.gold).toBe(gold - towerCost('wukong', 0));
    const t = g.towers[0]!;
    g.gold = 1000;
    g.command({ t: 'upgrade', tower: t.id });
    g.step();
    expect(t.tier).toBe(1);
    g.command({ t: 'sell', tower: t.id });
    g.step();
    expect(g.towers.length).toBe(0);
    expect(g.gold).toBe(1000 - towerCost('wukong', 1) + Math.floor((towerCost('wukong', 0) + towerCost('wukong', 1)) * 0.7));
  });

  it('applies armour to physical damage only', () => {
    const g = new Game('baigu');
    g.command({ t: 'call' });
    while (!g.enemies.length) g.step();
    const e = g.enemies[0]!;
    e.def = { ...e.def, armor: 0.5, mres: 0 };
    const hp = e.hp;
    g.damage(e, 10, 'phys');
    expect(e.hp).toBeCloseTo(hp - 5);
    g.damage(e, 10, 'magic');
    expect(e.hp).toBeCloseTo(hp - 15);
  });

  it('Bajie holds a demon in place', () => {
    const g = new Game('baigu');
    const pad = g.pads.findIndex((p) => roadDistance(p, g.paths) < 3);
    g.command({ t: 'build', pad, kind: 'bajie' });
    g.command({ t: 'call' });
    let held = false;
    for (let i = 0; i < 60 / DT && !held; i++) {
      g.step();
      held = g.enemies.some((e) => e.heldBy !== 0);
    }
    expect(held).toBe(true);
  });

  it('a disguised demon cannot be hit until revealed', () => {
    const g = new Game('baigu');
    g.command({ t: 'call' });
    while (!g.enemies.length) g.step();
    const e = g.enemies[0]!;
    e.revealed = false;
    expect(g.targetable(e)).toBe(false);
  });
});

describe('disguise', () => {
  for (const id of LEVEL_ORDER) {
    it(`${id}: a tier-1 Wukong on any pad sees through demons walking past (reveal range = attack range)`, () => {
      const g = new Game(id);
      for (const pad of g.pads) {
        const reach = WUKONG.tiers[0]!.range;
        // farthest a walker can be from the pad at its closest approach: pad-to-centre distance plus the lateral offset
        expect(roadDistance(pad, g.paths) + 0.45).toBeLessThanOrEqual(reach);
      }
    });
  }
});

describe('Wukong sees through disguises', () => {
  it('reveals and strikes a disguised demon that walks into his range', () => {
    const g = new Game('baigu');
    g.command({ t: 'build', pad: 0, kind: 'wukong' });
    g.command({ t: 'call' });
    let hidden = 0;
    let struck = false;
    for (let i = 0; i < 120 / DT && !struck; i++) {
      for (const e of g.enemies) if (e.def.id === 'skeleton' && e.revealed) e.revealed = false; // treat every walker as disguised
      hidden = Math.max(hidden, g.enemies.filter((e) => !e.revealed).length);
      g.step();
      struck = g.events.some((ev) => ev.e === 'strike' && ev.kind === 'wukong');
    }
    expect(hidden).toBeGreaterThan(0);
    expect(struck).toBe(true);
  });
});

describe('定身法', () => {
  it('stops demons in the circle for its seconds, then lets them go', () => {
    const g = new Game('baigu');
    g.command({ t: 'call' });
    while (g.enemies.length < 1 || g.time < 3) g.step();
    const e = g.enemies[0]!;
    g.command({ t: 'cast', spell: 'freeze', x: e.x, y: e.y });
    g.step();
    const d = e.d;
    g.runFor(SPELLS.freeze.seconds - 0.1);
    expect(e.d).toBe(d);
    g.runFor(0.5);
    expect(e.d).toBeGreaterThan(d);
    expect(g.spellAvailable('freeze')).toBe(false);
  });
});

describe('唐僧诵经', () => {
  it('needs no tower, slows every demon for its seconds, and dissolves the webs', () => {
    const g = new Game('pansi');
    g.command({ t: 'build', pad: 0, kind: 'shaseng' });
    g.command({ t: 'call' });
    while (g.enemies.length < 3 || g.time < 4) g.step();
    const tower = g.towers[0]!;
    tower.webbed = true;
    tower.disabledUntil = g.time + 99;
    expect(g.spellAvailable('chant')).toBe(true);
    g.command({ t: 'cast', spell: 'chant', x: 0, y: 0 });
    g.step();
    expect(tower.webbed).toBe(false);
    expect(g.time).toBeGreaterThanOrEqual(tower.disabledUntil);
    for (const e of g.enemies) {
      expect(e.slow).toBe(SPELLS.chant.slow);
      expect(e.slowUntil).toBeCloseTo(g.time + SPELLS.chant.seconds, 1);
      expect(e.slowBy).toBe('chant');
    }
    expect(g.spellAvailable('chant')).toBe(false);
  });

  it('wards the towers for its seconds: a sister ready meanwhile wastes her web and cannot seal one right after', () => {
    const g = new Game('pansi');
    g.command({ t: 'build', pad: 0, kind: 'shaseng' });
    g.step();
    const tower = g.towers[0]!;
    const sister = sisterBy(g, tower);
    g.command({ t: 'cast', spell: 'chant', x: 0, y: 0 });
    sister.abilityAt = g.time;
    for (let i = 0; i < (SPELLS.chant.seconds - 0.1) / DT; i++) {
      g.step();
      expect(tower.webbed).toBe(false);
    }
    expect(sister.abilityAt).toBeGreaterThan(g.time + 5);
    g.runFor(0.5);
    expect(tower.webbed).toBe(false);
  });
});

describe('白龙马', () => {
  it('slows a demon its water hits, and marks the slow as water', () => {
    const g = new Game('baigu');
    const pad = g.pads.map((p, i) => ({ i, n: g.paths[0]!.nearest(p) })).sort((a, b) => a.n.dist - b.n.dist)[0]!;
    g.command({ t: 'build', pad: pad.i, kind: 'dragon' });
    g.step();
    const e = spawn(g, 'corpse', 0, pad.n.d);
    for (let i = 0; i < 4 / DT && !(e.slowUntil > g.time); i++) g.step();
    expect(e.slowUntil).toBeGreaterThan(g.time);
    expect(e.slow).toBe(DRAGON.slow);
    expect(e.slowBy).toBe('water');
  });
});

describe('蜘蛛精吐丝', () => {
  it('seals the nearest tower in reach when ready', () => {
    const g = new Game('pansi');
    g.command({ t: 'build', pad: 0, kind: 'shaseng' });
    g.step();
    const tower = g.towers[0]!;
    const sister = sisterBy(g, tower);
    sister.abilityAt = g.time;
    g.step();
    expect(tower.webbed).toBe(true);
  });

  it('with no tower in reach, spits anyway and waits her whole cooldown (never holds a web back)', () => {
    const g = new Game('pansi');
    const sister = spawn(g, 'sister', 0, 0);
    sister.abilityAt = g.time;
    g.step();
    expect(sister.abilityAt).toBeGreaterThan(g.time + 5);
  });
});

describe('观音甘露', () => {
  it('hits the demons in the circle when the dew lands, and they stop short', () => {
    const g = new Game('baigu');
    g.command({ t: 'call' });
    while (g.enemies.length < 1 || g.time < 4) g.step();
    const e = g.enemies[0]!;
    e.hp = 1000; // survives the dew, to be seen stopping
    const hp = e.hp;
    g.command({ t: 'cast', spell: 'ganlu', x: e.x, y: e.y });
    g.runFor(SPELLS.ganlu.delay + 0.05);
    expect(e.hp).toBeLessThan(hp);
    const d = e.d;
    g.runFor(SPELLS.ganlu.pause - 0.2);
    expect(e.d).toBe(d);
    g.runFor(0.4);
    expect(e.d).toBeGreaterThan(d);
  });
});

describe('芭蕉扇', () => {
  it('carries ground demons back along the road over a moment, then lets them walk on', () => {
    const g = new Game('huoyan');
    g.command({ t: 'call' });
    while (g.enemies.filter((e) => !e.def.flying && e.d > 3).length < 1 || g.time < 4) g.step();
    const e = g.enemies.find((x) => !x.def.flying && x.d > 3)!;
    const d = e.d;
    g.command({ t: 'cast', spell: 'fan', x: 0, y: 0 });
    g.runFor(SPELLS.fan.blowDelay - 0.05); // stands still while the whirlwinds fade in
    expect(e.d).toBeCloseTo(d, 5);
    g.runFor(0.05 + SPELLS.fan.blowSeconds / 3);
    expect(e.d).toBeLessThan(d);
    expect(e.d).toBeGreaterThan(d - SPELLS.fan.push);
    g.runFor(SPELLS.fan.blowSeconds);
    expect(e.d).toBeLessThan(d - SPELLS.fan.push + 0.6);
    expect(e.blow).toBeUndefined();
    const back = e.d;
    g.runFor(0.5);
    expect(e.d).toBeGreaterThan(back);
  });
});

describe('balance (normal difficulty)', () => {
  for (const id of LEVEL_ORDER) {
    it(`${id}: a good player wins, an idle one loses fast`, () => {
      const good = playOut(new Game(id, 'normal', 1), 'good', 1);
      expect(good.result).toBe('won');
      expect(good.zen / good.zenMax).toBeGreaterThanOrEqual(0.2);
      const idle = playOut(new Game(id, 'normal', 1), 'idle', 1);
      expect(idle.result).toBe('lost');
      expect(idle.time).toBeLessThan(150);
    });
  }
});
