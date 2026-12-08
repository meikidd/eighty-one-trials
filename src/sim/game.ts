import { Rng } from '../core/rng.ts';
import { enemyDef, type EnemyDef } from '../data/enemies.ts';
import { DIFFICULTY, LEVELS, ROAD_HALF, type LevelDef } from '../data/levels.ts';
import { SPELLS } from '../data/spells.ts';
import { BAJIE, DRAGON, SELL_REFUND, SHASENG, WUKONG, towerCost, type SoldierStats } from '../data/towers.ts';
import { buildWaves, WAVES, type Spawn, type WaveDef } from '../data/waves.ts';
import { Path } from './path.ts';
import type { DamageType, Difficulty, LevelId, SpellId, TowerKind, Vec } from './types.ts';

/**
 * The whole game rules, with no DOM and no rendering: a fixed 60 Hz step, a seeded RNG and player commands applied
 * at step boundaries, so a run is fully determined by (level, difficulty, seed, commands). Runs in the browser and
 * in Node (the balance bot in tools/sim).
 */

export const DT = 1 / 60;
/** The vents erupt every VENT_EVERY ticks, at VENT_AT into each period. */
const VENT_EVERY = 600;
const VENT_AT = 300;

export interface Enemy {
  id: number;
  def: EnemyDef;
  hp: number;
  maxHp: number;
  path: Path;
  pathIndex: number;
  d: number;
  lat: number;
  x: number;
  y: number;
  /** Soldier holding it (0: none). */
  heldBy: number;
  atkCd: number;
  abilityAt: number;
  slowUntil: number;
  slow: number;
  /** What slowed it last (the renderer marks the two differently): the White Dragon Horse's water or Tang's chant. */
  slowBy: 'water' | 'chant';
  pauseUntil: number;
  invulnUntil: number;
  /** 定身法: no moving, attacking or abilities until then. */
  frozenUntil: number;
  /** 芭蕉扇: being blown back along the road from `from` to `to` (path distance), starting at time `at` (it stands
   *  still until then, while the whirlwinds fade in). */
  blow?: { from: number; to: number; at: number };
  revealed: boolean;
  alive: boolean;
  flashUntil: number;
  summoned: boolean;
}

export interface Soldier {
  id: number;
  /** Owning tower (0: a monkey clone from the spell). */
  tower: number;
  hero: boolean;
  x: number;
  y: number;
  homeX: number;
  homeY: number;
  hp: number;
  maxHp: number;
  dmg: [number, number];
  interval: number;
  cd: number;
  target: number;
  alive: boolean;
  respawnAt: number;
  expires: number;
}

export interface Tower {
  id: number;
  kind: TowerKind;
  tier: number;
  pad: number;
  x: number;
  y: number;
  cd: number;
  spent: number;
  disabledUntil: number;
  webbed: boolean;
  hits: number;
  /** Last time it struck, and the x of what it struck (for the renderer's attack animation and facing). */
  firedAt: number;
  aimX: number;
  aimY: number;
  rallyX: number;
  rallyY: number;
}

export interface Shell {
  tower: number;
  fromX: number;
  fromY: number;
  x: number;
  y: number;
  launched: number;
  lands: number;
  dmg: number;
  splash: number;
  sandSlow: number;
}

export interface Zone {
  kind: 'sand' | 'fire';
  x: number;
  y: number;
  r: number;
  until: number;
  slow: number;
  dps: number;
}

export type Cmd =
  | { t: 'build'; pad: number; kind: TowerKind }
  | { t: 'upgrade'; tower: number }
  | { t: 'sell'; tower: number }
  | { t: 'rally'; tower: number; x: number; y: number }
  | { t: 'call' }
  | { t: 'cast'; spell: SpellId; x: number; y: number };

// Events only report what happened (for drawing and sound); nothing in the simulation reads them back.
export type GameEvent =
  | { e: 'strike'; kind: TowerKind; x1: number; y1: number; x2: number; y2: number; target: number }
  /** Sha Seng's staff leaves his hands (it lands, as a boom, SHASENG.flight seconds later). */
  | { e: 'throw'; x: number; y: number }
  /** sand: it leaves quicksand behind (tiers 2 and 3). */
  | { e: 'boom'; x: number; y: number; r: number; sand: boolean }
  /** A blow struck in a fight on the road: Bajie himself, one of his soldiers, or a hair clone. */
  | { e: 'melee'; x: number; y: number; who: 'hero' | 'soldier' | 'clone' }
  | { e: 'hit'; x: number; y: number }
  | { e: 'miss'; x: number; y: number }
  | { e: 'die'; x: number; y: number; kind: string; gold: number; id: number }
  | { e: 'fall'; x: number; y: number; tower: number; hero: boolean }
  | { e: 'leak'; kind: string; zen: number }
  | { e: 'build'; x: number; y: number; kind: TowerKind; upgrade: boolean }
  | { e: 'sell'; x: number; y: number; gold: number }
  /** early: the player called it before its time and took the bonus. */
  | { e: 'wave'; n: number; boss?: string; early: boolean }
  | { e: 'cast'; spell: SpellId; x: number; y: number; r: number }
  | { e: 'ability'; kind: string; x: number; y: number; r: number }
  | { e: 'shift'; kind: string; x: number; y: number }
  | { e: 'vent'; x: number; y: number }
  | { e: 'pot'; x1: number; y1: number; x2: number; y2: number }
  | { e: 'web'; x: number; y: number }
  | { e: 'reveal'; x: number; y: number }
  /** The white bull barges through soldiers in its way. */
  | { e: 'charge'; x: number; y: number }
  | { e: 'end'; won: boolean };

export type Result = 'playing' | 'won' | 'lost';

const SOLDIER_REACH = 0.6;
/** A soldier walking up to its target or home has arrived within this much of the spot. Its last step is meant to land
 *  exactly on reach, but rounding can leave it a hair outside, from where each further step is too small to move it at
 *  all: it then stood still for good without ever striking (or, at home, healing). Found in playtest, 2026-12-08. */
const ARRIVE_SLACK = 1e-6;
const HOLD_REACH = 0.8;

export class Game {
  readonly level: LevelDef;
  readonly difficulty: Difficulty;
  readonly paths: Path[];
  /** Flight lines for flyers: each route with its corners cut. */
  readonly airPaths: Path[];
  readonly pads: Vec[];
  readonly waves: WaveDef[];
  readonly tang: Vec;
  readonly zenMax: number;
  private readonly rng: Rng;
  private readonly hpMul: number;
  private readonly goldMul: number;

  tick = 0;
  time = 0;
  gold: number;
  zen: number;
  /** Waves started so far (0 before the first call). */
  wave = 0;
  result: Result = 'playing';
  /** Time the next wave starts on its own (null: waiting for the player, or no waves left). */
  nextWaveAt: number | null = null;
  queue: (Spawn & { at: number })[] = [];
  enemies: Enemy[] = [];
  towers: Tower[] = [];
  soldiers: Soldier[] = [];
  shells: Shell[] = [];
  zones: Zone[] = [];
  /** Guanyin's dew on its way down: lands at `at`. */
  private dews: { at: number; x: number; y: number }[] = [];
  ventsOffUntil = 0;
  /** While Tang Sanzang's chant lasts, no tower can be webbed shut. */
  wardUntil = 0;
  /** Time each spell is ready again. */
  ready: Record<SpellId, number> = { ganlu: 0, clones: 0, freeze: 0, fan: 0, chant: 0 };
  events: GameEvent[] = [];
  leaked = 0;
  private nextId = 1;
  private pending: Cmd[] = [];

  constructor(levelId: LevelId, difficulty: Difficulty = 'normal', seed = 1) {
    this.level = LEVELS[levelId];
    this.difficulty = difficulty;
    this.rng = new Rng(seed);
    const diff = DIFFICULTY[difficulty];
    this.hpMul = diff.hp * this.level.hpScale;
    this.goldMul = diff.gold;
    this.zen = this.zenMax = diff.zen;
    this.gold = this.level.startGold;
    this.paths = this.level.paths.map((pts) => new Path(pts));
    const end = this.level.paths[0]!.at(-1)!;
    this.tang = { x: end.x, y: end.y };
    // Flyers follow the road from above, cutting the corners: every other bend is skipped.
    this.airPaths = this.level.paths.map((pts) => new Path(pts.filter((_, i) => i === 0 || i === pts.length - 1 || i % 2 === 0)));
    this.pads = this.level.pads.map((q) => ({ x: q.x, y: q.y }));
    this.waves = buildWaves(this.level, seed);
  }

  // ------------------------------------------------------------------------------------------- commands

  /** Queue a player command; it is applied at the start of the next step. */
  command(c: Cmd): void {
    this.pending.push(c);
  }

  canCall(): boolean {
    return this.result === 'playing' && this.wave < this.waves.length && this.queue.length === 0;
  }

  earlyBonus(): number {
    if (this.nextWaveAt === null || this.wave === 0) return 0;
    return Math.floor(Math.max(0, this.nextWaveAt - this.time) * WAVES.earlyBonus * this.goldMul);
  }

  towerAt(pad: number): Tower | undefined {
    return this.towers.find((t) => t.pad === pad);
  }

  /** Is p on the road and within reach of tower t's rally range? */
  rallyValid(t: Tower, p: Vec): boolean {
    return Math.hypot(p.x - t.x, p.y - t.y) <= BAJIE.rallyRange && this.onRoad(p);
  }

  onRoad(p: Vec): boolean {
    return this.paths.some((path) => path.nearest(p).dist <= ROAD_HALF);
  }

  private apply(c: Cmd): void {
    if (this.result !== 'playing') return;
    switch (c.t) {
      case 'build': {
        const pad = this.pads[c.pad];
        const cost = towerCost(c.kind, 0);
        if (!pad || this.towerAt(c.pad) || this.gold < cost) return;
        this.gold -= cost;
        const t: Tower = { id: this.nextId++, kind: c.kind, tier: 0, pad: c.pad, x: pad.x, y: pad.y, cd: 0.3, spent: cost, disabledUntil: 0, webbed: false, hits: 0, firedAt: -99, aimX: pad.x, aimY: pad.y, rallyX: pad.x, rallyY: pad.y };
        if (c.kind === 'bajie') {
          const r = this.defaultRally(pad);
          t.rallyX = r.x;
          t.rallyY = r.y;
        }
        this.towers.push(t);
        if (c.kind === 'bajie') this.syncSoldiers(t);
        this.events.push({ e: 'build', x: t.x, y: t.y, kind: t.kind, upgrade: false });
        return;
      }
      case 'upgrade': {
        const t = this.towers.find((x) => x.id === c.tower);
        if (!t) return;
        const cost = towerCost(t.kind, t.tier + 1);
        if (this.gold < cost) return;
        this.gold -= cost;
        t.spent += cost;
        t.tier++;
        if (t.kind === 'bajie') this.syncSoldiers(t);
        this.events.push({ e: 'build', x: t.x, y: t.y, kind: t.kind, upgrade: true });
        return;
      }
      case 'sell': {
        const t = this.towers.find((x) => x.id === c.tower);
        if (!t) return;
        const refund = Math.floor(t.spent * SELL_REFUND);
        this.gold += refund;
        for (const s of this.soldiers) if (s.tower === t.id) this.killSoldier(s, false);
        this.soldiers = this.soldiers.filter((s) => s.tower !== t.id);
        this.towers = this.towers.filter((x) => x !== t);
        this.events.push({ e: 'sell', x: t.x, y: t.y, gold: refund });
        return;
      }
      case 'rally': {
        const t = this.towers.find((x) => x.id === c.tower);
        if (!t || t.kind !== 'bajie' || !this.rallyValid(t, c)) return;
        t.rallyX = c.x;
        t.rallyY = c.y;
        this.placeHomes(t);
        for (const s of this.soldiers) if (s.tower === t.id) this.release(s);
        return;
      }
      case 'call': {
        if (!this.canCall()) return;
        const bonus = this.earlyBonus();
        this.gold += bonus;
        this.startWave(bonus > 0);
        return;
      }
      case 'cast':
        this.cast(c.spell, c);
        return;
    }
  }

  private defaultRally(pad: Vec): Vec {
    let best = { x: pad.x, y: pad.y, dist: Infinity };
    for (const path of this.paths) {
      const n = path.nearest(pad);
      if (n.dist < best.dist) best = { x: n.x, y: n.y, dist: n.dist };
    }
    const k = Math.min(1, (BAJIE.rallyRange - 0.05) / Math.max(best.dist, 1e-6));
    return { x: pad.x + (best.x - pad.x) * k, y: pad.y + (best.y - pad.y) * k };
  }

  /** Bring a Bajie tower's soldiers in line with its tier: new stats, full health, extra soldiers added. */
  private syncSoldiers(t: Tower): void {
    const stats = BAJIE.tiers[t.tier]!.soldiers;
    const mine = this.soldiers.filter((s) => s.tower === t.id);
    stats.forEach((st: SoldierStats, i: number) => {
      let s = mine[i];
      if (!s) {
        s = { id: this.nextId++, tower: t.id, hero: st.hero, x: t.x, y: t.y, homeX: t.x, homeY: t.y, hp: 0, maxHp: 0, dmg: [0, 0], interval: 1, cd: 0, target: 0, alive: true, respawnAt: 0, expires: Infinity };
        this.soldiers.push(s);
      }
      s.maxHp = st.hp;
      s.hp = st.hp;
      s.dmg = st.dmg;
      s.interval = st.interval;
      s.hero = st.hero;
      if (!s.alive) {
        s.alive = true;
        s.x = t.x;
        s.y = t.y;
      }
    });
    this.placeHomes(t);
  }

  private placeHomes(t: Tower): void {
    const mine = this.soldiers.filter((s) => s.tower === t.id);
    const offs = [{ x: 0, y: 0 }, { x: -0.55, y: 0.35 }, { x: 0.55, y: 0.35 }];
    mine.forEach((s, i) => {
      const o = offs[i % offs.length]!;
      s.homeX = t.rallyX + o.x;
      s.homeY = t.rallyY + o.y;
    });
  }

  // ------------------------------------------------------------------------------------------- spells

  spellAvailable(spell: SpellId): boolean {
    return (spell === 'ganlu' || spell === 'clones' || spell === this.level.power) && this.time >= this.ready[spell] && this.result === 'playing';
  }

  private cast(spell: SpellId, at: Vec): void {
    if (!this.spellAvailable(spell)) return;
    switch (spell) {
      case 'ganlu': {
        const s = SPELLS.ganlu;
        this.dews.push({ at: this.time + s.delay, x: at.x, y: at.y });
        this.events.push({ e: 'cast', spell, x: at.x, y: at.y, r: s.radius });
        break;
      }
      case 'clones': {
        const s = SPELLS.clones;
        let best = { x: 0, y: 0, dist: Infinity };
        for (const path of this.paths) {
          const n = path.nearest(at);
          if (n.dist < best.dist) best = { x: n.x, y: n.y, dist: n.dist };
        }
        if (best.dist > s.snap) return;
        for (let i = 0; i < s.count; i++) {
          const a = (i / s.count) * Math.PI * 2;
          const hx = best.x + Math.cos(a) * 0.45;
          const hy = best.y + Math.sin(a) * 0.45;
          this.soldiers.push({ id: this.nextId++, tower: 0, hero: false, x: hx, y: hy, homeX: hx, homeY: hy, hp: s.hp, maxHp: s.hp, dmg: s.dmg, interval: s.interval, cd: 0, target: 0, alive: true, respawnAt: 0, expires: this.time + s.life });
        }
        this.events.push({ e: 'cast', spell, x: best.x, y: best.y, r: 1.2 });
        break;
      }
      case 'freeze': {
        const s = SPELLS.freeze;
        for (const e of this.enemies) {
          if (!e.alive || Math.hypot(e.x - at.x, e.y - at.y) > s.radius) continue;
          e.frozenUntil = Math.max(e.frozenUntil, this.time + (e.def.role === 'boss' ? s.bossSeconds : s.seconds));
        }
        this.events.push({ e: 'cast', spell, x: at.x, y: at.y, r: s.radius });
        break;
      }
      case 'fan': {
        const s = SPELLS.fan;
        for (const e of this.enemies) {
          if (!e.alive || e.def.flying) continue;
          // carried back by the gust over a moment, not set down at once
          e.blow = { from: e.d, to: Math.max(0, e.d - (e.def.role === 'boss' ? s.bossPush : s.push)), at: this.time + s.blowDelay };
          this.unhold(e);
        }
        this.ventsOffUntil = this.time + s.ventsOff;
        this.zones = this.zones.filter((z) => z.kind !== 'fire');
        this.events.push({ e: 'cast', spell, x: this.tang.x, y: this.tang.y, r: 0 });
        break;
      }
      case 'chant': {
        const s = SPELLS.chant;
        // Tang Sanzang chants: the whole field slows, every web sealing a tower dissolves, and for as long as the
        // chant lasts no new web takes hold
        for (const e of this.enemies) {
          if (!e.alive) continue;
          e.slow = s.slow;
          e.slowUntil = this.time + s.seconds;
          e.slowBy = 'chant';
        }
        for (const t of this.towers) {
          if (t.webbed) {
            t.webbed = false;
            t.disabledUntil = this.time;
          }
        }
        this.wardUntil = this.time + s.seconds;
        this.events.push({ e: 'cast', spell, x: this.tang.x, y: this.tang.y, r: 0 });
        break;
      }
    }
    this.ready[spell] = this.time + SPELLS[spell].cd;
  }

  // ------------------------------------------------------------------------------------------- step

  step(): void {
    this.events = [];
    for (const c of this.pending) this.apply(c);
    this.pending = [];
    if (this.result !== 'playing') return;
    this.tick++;
    this.time = this.tick * DT;

    this.updateWaves();
    this.updateZones();
    for (const e of this.enemies) if (e.alive) this.updateEnemy(e);
    this.updateVents();
    for (const s of this.soldiers) this.updateSoldier(s);
    for (const t of this.towers) this.updateTower(t);
    this.updateShells();
    for (const d of this.dews) if (d.at <= this.time) this.landDew(d.x, d.y);
    if (this.dews.length) this.dews = this.dews.filter((d) => d.at > this.time);

    this.enemies = this.enemies.filter((e) => e.alive);
    this.soldiers = this.soldiers.filter((s) => s.tower !== 0 || (s.alive && this.time < s.expires));
    if (this.zen <= 0) this.finish(false);
    else if (this.wave === this.waves.length && this.queue.length === 0 && this.enemies.length === 0) this.finish(true);
  }

  /** Guanyin's dew lands: hurts demons (they flash like any hit and stop short) and fully heals our soldiers in the
   *  circle. */
  private landDew(x: number, y: number): void {
    const s = SPELLS.ganlu;
    for (const e of this.enemies) {
      if (!e.alive || !this.targetable(e) || Math.hypot(e.x - x, e.y - y) > s.radius) continue;
      this.damage(e, s.dmg, 'magic');
      e.pauseUntil = Math.max(e.pauseUntil, this.time + (e.def.role === 'boss' ? s.bossPause : s.pause));
    }
    for (const sd of this.soldiers) if (sd.alive && Math.hypot(sd.x - x, sd.y - y) <= s.radius) sd.hp = sd.maxHp;
  }

  /** Run until the result is decided or `seconds` of game time pass. */
  runFor(seconds: number): void {
    const end = this.time + seconds;
    while (this.result === 'playing' && this.time < end) this.step();
  }

  private finish(won: boolean): void {
    this.result = won ? 'won' : 'lost';
    this.events.push({ e: 'end', won });
  }

  private startWave(early = false): void {
    const w = this.waves[this.wave];
    if (!w) return;
    for (const s of w.spawns) this.queue.push({ ...s, at: this.time + s.t });
    const last = w.spawns.reduce((m, s) => Math.max(m, s.t), 0);
    this.wave++;
    this.nextWaveAt = this.wave < this.waves.length ? this.time + last + WAVES.gap : null;
    this.events.push({ e: 'wave', n: this.wave, boss: w.boss, early });
  }

  private updateWaves(): void {
    const due = this.queue.filter((q) => q.at <= this.time);
    if (due.length) {
      this.queue = this.queue.filter((q) => q.at > this.time);
      for (const q of due) this.spawn(q.kind, q.path, 0);
    }
    if (this.nextWaveAt !== null && this.time >= this.nextWaveAt && this.queue.length === 0) this.startWave();
  }

  private spawn(kind: string, pathIndex: number, d: number): Enemy {
    const def = enemyDef(kind);
    const path = def.flying ? this.airPaths[pathIndex % this.airPaths.length]! : this.paths[pathIndex % this.paths.length]!;
    const hp = def.hp * this.hpMul;
    const e: Enemy = {
      id: this.nextId++, def, hp, maxHp: hp, path, pathIndex, d, lat: def.role === 'boss' || def.flying ? 0 : this.rng.range(-0.45, 0.45), x: 0, y: 0,
      heldBy: 0, atkCd: 0, abilityAt: this.time + 3, slowUntil: 0, slow: 0, slowBy: 'water', pauseUntil: 0, invulnUntil: 0, frozenUntil: 0,
      revealed: def.trait !== 'disguise', alive: true, flashUntil: 0, summoned: false,
    };
    this.place(e);
    this.enemies.push(e);
    return e;
  }

  private place(e: Enemy): void {
    const q = e.path.at(e.d);
    e.x = q.x - q.dy * e.lat;
    e.y = q.y + q.dx * e.lat;
  }

  remaining(e: Enemy): number {
    return e.path.length - e.d;
  }

  targetable(e: Enemy): boolean {
    return e.alive && e.revealed;
  }

  private soldierById(id: number): Soldier | undefined {
    return id ? this.soldiers.find((s) => s.id === id) : undefined;
  }

  private unhold(e: Enemy): void {
    const s = this.soldierById(e.heldBy);
    if (s && s.target === e.id) s.target = 0;
    e.heldBy = 0;
  }

  private release(s: Soldier): void {
    const e = this.enemies.find((x) => x.id === s.target);
    if (e && e.heldBy === s.id) e.heldBy = 0;
    s.target = 0;
  }

  private updateZones(): void {
    this.zones = this.zones.filter((z) => z.until > this.time);
  }

  /** Seconds until the vents next erupt (every 10 s, the first 5 s into the level; they skip it while put out). */
  ventIn(): number {
    return ((VENT_AT - (this.tick % VENT_EVERY) + VENT_EVERY) % VENT_EVERY) * DT;
  }

  private updateVents(): void {
    const vents = this.level.vents;
    if (!vents || this.time < this.ventsOffUntil) return;
    if (this.tick % VENT_EVERY !== VENT_AT) return;
    for (const v of vents) {
      this.events.push({ e: 'vent', x: v.x, y: v.y });
      for (const s of this.soldiers) if (s.alive && Math.hypot(s.x - v.x, s.y - v.y) <= 1.0) this.hurtSoldier(s, 20);
    }
  }

  private updateEnemy(e: Enemy): void {
    const t = this.time;
    let slow = t < e.slowUntil ? e.slow : 0;
    if (!e.def.flying) for (const z of this.zones) if (z.kind === 'sand' && Math.hypot(e.x - z.x, e.y - z.y) <= z.r) slow = Math.max(slow, z.slow);
    if (e.blow) {
      // blown back by the fan: nothing else until it lands, easing out
      const p = Math.max(0, Math.min(1, (t - e.blow.at) / SPELLS.fan.blowSeconds));
      e.d = e.blow.from + (e.blow.to - e.blow.from) * (1 - (1 - p) * (1 - p));
      this.place(e);
      if (p >= 1) e.blow = undefined;
      return;
    }
    if (t < e.frozenUntil) return;

    this.enemyAbility(e);
    if (!e.alive) return;

    const holder = this.soldierById(e.heldBy);
    if (e.heldBy && (!holder || !holder.alive)) e.heldBy = 0;
    const held = holder && holder.alive && Math.hypot(holder.x - e.x, holder.y - e.y) <= HOLD_REACH;
    if (held && holder) {
      if (t >= e.atkCd && e.def.atk > 0) {
        e.atkCd = t + e.def.atkInterval;
        this.hurtSoldier(holder, e.def.atk);
      }
      return;
    }
    if (t < e.pauseUntil) return;
    e.d += e.def.speed * (1 - slow) * DT;
    this.place(e);
    if (e.d >= e.path.length) {
      e.alive = false;
      this.unhold(e);
      this.zen -= e.def.leak;
      this.leaked += e.def.leak;
      this.events.push({ e: 'leak', kind: e.def.id, zen: e.def.leak });
    }
  }

  private enemyAbility(e: Enemy): void {
    const t = this.time;
    switch (e.def.trait) {
      case 'pot': {
        if (t < e.abilityAt || e.heldBy) return;
        const s = this.soldiers.find((x) => x.alive && Math.hypot(x.x - e.x, x.y - e.y) <= 2.5);
        if (!s) return;
        e.abilityAt = t + 4;
        e.pauseUntil = t + 1.2;
        this.events.push({ e: 'pot', x1: e.x, y1: e.y, x2: s.x, y2: s.y });
        for (const o of this.soldiers) if (o.alive && Math.hypot(o.x - s.x, o.y - s.y) <= 1.0) this.hurtSoldier(o, 15);
        this.zones.push({ kind: 'fire', x: s.x, y: s.y, r: 0.8, until: t + 2, slow: 0, dps: 8 });
        return;
      }
      case 'web': {
        if (t < e.abilityAt) return;
        // she spits whenever she is ready, a tower in reach or not (no tower in reach, or the chant warding them
        // all: the silk is wasted and she waits her whole cooldown), so she never holds a web back to throw the
        // moment one comes free
        e.abilityAt = t + 10;
        if (t < this.wardUntil) return;
        let best: Tower | undefined;
        let bd = 3;
        for (const tw of this.towers) {
          const d = Math.hypot(tw.x - e.x, tw.y - e.y);
          if (!tw.webbed && d <= bd) {
            bd = d;
            best = tw;
          }
        }
        if (!best) return;
        best.webbed = true;
        best.disabledUntil = Math.max(best.disabledUntil, t + 4);
        this.events.push({ e: 'web', x: best.x, y: best.y });
        return;
      }
      case 'fan': {
        if (t < e.abilityAt) return;
        e.abilityAt = t + 8;
        for (const s of this.soldiers) {
          if (!s.alive || Math.hypot(s.x - e.x, s.y - e.y) > 2.5) continue;
          this.release(s);
          s.x = s.homeX;
          s.y = s.homeY;
        }
        this.unhold(e);
        for (const tw of this.towers) if (Math.hypot(tw.x - e.x, tw.y - e.y) <= 2.5) tw.disabledUntil = Math.max(tw.disabledUntil, t + 1.5);
        this.events.push({ e: 'ability', kind: 'fan', x: e.x, y: e.y, r: 2.5 });
        return;
      }
      case 'goldLight': {
        if (t < e.abilityAt) return;
        e.abilityAt = t + 12;
        const q = e.path.at(e.d);
        for (const tw of this.towers) {
          const dx = tw.x - e.x;
          const dy = tw.y - e.y;
          const d = Math.hypot(dx, dy);
          if (d <= 4 && (dx * q.dx + dy * q.dy) / (d || 1) > Math.cos((50 * Math.PI) / 180)) tw.disabledUntil = Math.max(tw.disabledUntil, t + 3);
        }
        this.events.push({ e: 'ability', kind: 'goldLight', x: e.x, y: e.y, r: 4 });
        return;
      }
      case 'charge': {
        let barged = false;
        for (const s of this.soldiers) {
          if (!s.alive || Math.hypot(s.x - e.x, s.y - e.y) > 0.9) continue;
          barged = true;
          this.release(s);
          s.x = s.homeX + (s.homeX - e.x) * 0.3;
          s.y = s.homeY + (s.homeY - e.y) * 0.3;
          this.hurtSoldier(s, 20);
        }
        if (barged) this.events.push({ e: 'charge', x: e.x, y: e.y });
        e.heldBy = 0;
        return;
      }
      default:
        return;
    }
  }

  private updateSoldier(s: Soldier): void {
    const t = this.time;
    if (!s.alive) {
      if (s.tower && s.respawnAt && t >= s.respawnAt) {
        const tw = this.towers.find((x) => x.id === s.tower);
        if (!tw) return;
        s.alive = true;
        s.hp = s.maxHp;
        s.x = tw.x;
        s.y = tw.y;
        s.respawnAt = 0;
      }
      return;
    }
    if (s.tower === 0 && t >= s.expires) {
      this.killSoldier(s, false);
      return;
    }
    let target = this.enemies.find((e) => e.id === s.target);
    if (target && (!target.alive || !this.holdable(target) || Math.hypot(target.x - s.homeX, target.y - s.homeY) > BAJIE.engageRadius * 1.6)) {
      this.release(s);
      target = undefined;
    }
    if (!target) {
      let best: Enemy | undefined;
      let bestScore = Infinity;
      for (const e of this.enemies) {
        if (!this.holdable(e)) continue;
        const d = Math.hypot(e.x - s.homeX, e.y - s.homeY);
        if (d > BAJIE.engageRadius) continue;
        const score = d + (e.heldBy ? 3 : 0);
        if (score < bestScore) {
          bestScore = score;
          best = e;
        }
      }
      if (best) {
        target = best;
        s.target = best.id;
        if (!best.heldBy) best.heldBy = s.id;
      }
    }
    const goX = target ? target.x : s.homeX;
    const goY = target ? target.y : s.homeY;
    const dx = goX - s.x;
    const dy = goY - s.y;
    const d = Math.hypot(dx, dy);
    const reach = target ? SOLDIER_REACH : 0.05;
    if (d > reach + ARRIVE_SLACK) {
      const step = Math.min(d - reach, BAJIE.speed * DT);
      s.x += (dx / d) * step;
      s.y += (dy / d) * step;
    } else if (target) {
      if (t >= s.cd) {
        s.cd = t + s.interval;
        const dmg = this.rng.range(s.dmg[0], s.dmg[1]);
        this.events.push({ e: 'melee', x: target.x, y: target.y, who: s.hero ? 'hero' : s.tower ? 'soldier' : 'clone' });
        const tw = s.hero ? this.towers.find((x) => x.id === s.tower) : undefined;
        if (tw && tw.tier === 2) {
          for (const e of this.enemies) if (e.alive && e.heldBy && Math.hypot(e.x - target.x, e.y - target.y) <= BAJIE.sweepRadius) this.damage(e, dmg, 'phys');
        } else this.damage(target, dmg, 'phys');
      }
    } else if (s.hp < s.maxHp) {
      s.hp = Math.min(s.maxHp, s.hp + s.maxHp * BAJIE.regenPerSec * DT);
    }
  }

  private holdable(e: Enemy): boolean {
    return e.alive && !e.def.flying && e.revealed && e.def.trait !== 'charge';
  }

  private hurtSoldier(s: Soldier, dmg: number): void {
    if (!s.alive) return;
    s.hp -= dmg;
    if (s.hp <= 0) this.killSoldier(s, true);
  }

  private killSoldier(s: Soldier, respawn: boolean): void {
    if (s.alive) this.events.push({ e: 'fall', x: s.x, y: s.y, tower: s.tower, hero: s.hero });
    this.release(s);
    for (const e of this.enemies) if (e.heldBy === s.id) e.heldBy = 0;
    s.alive = false;
    s.hp = 0;
    s.respawnAt = respawn && s.tower ? this.time + BAJIE.respawn : 0;
  }

  /** Living, targetable enemy in range that is closest to Tang Sanzang. */
  private pickTarget(x: number, y: number, range: number, air: boolean): Enemy | undefined {
    let best: Enemy | undefined;
    let br = Infinity;
    for (const e of this.enemies) {
      if (!this.targetable(e) || (e.def.flying && !air)) continue;
      if (Math.hypot(e.x - x, e.y - y) > range) continue;
      const r = this.remaining(e);
      if (r < br) {
        br = r;
        best = e;
      }
    }
    return best;
  }

  private updateTower(tw: Tower): void {
    const t = this.time;
    if (tw.webbed && t >= tw.disabledUntil) tw.webbed = false;
    if (t < tw.disabledUntil || tw.kind === 'bajie') return;
    if (tw.kind === 'wukong') {
      const st = WUKONG.tiers[tw.tier]!;
      // 火眼金睛 (passive): any disguised demon inside his attack range is seen through, then fought like any other
      for (const e of this.enemies)
        if (e.alive && !e.revealed && Math.hypot(e.x - tw.x, e.y - tw.y) <= st.range) {
          e.revealed = true;
          this.events.push({ e: 'reveal', x: e.x, y: e.y });
        }
      if (t < tw.cd) return;
      const e = this.pickTarget(tw.x, tw.y, st.range, true);
      if (!e) return;
      tw.cd = t + st.interval;
      tw.hits++;
      tw.firedAt = t;
      tw.aimX = e.x;
      tw.aimY = e.y;
      this.events.push({ e: 'strike', kind: 'wukong', x1: tw.x, y1: tw.y, x2: e.x, y2: e.y, target: e.id });
      this.damage(e, st.dmg, 'phys');
      if (tw.tier === 2 && tw.hits % WUKONG.cloneEvery === 0) {
        const others = this.enemies.filter((o) => o !== e && this.targetable(o) && Math.hypot(o.x - tw.x, o.y - tw.y) <= st.range).sort((a, b) => Math.hypot(a.x - tw.x, a.y - tw.y) - Math.hypot(b.x - tw.x, b.y - tw.y));
        for (const o of others.slice(0, WUKONG.cloneTargets)) {
          this.events.push({ e: 'strike', kind: 'wukong', x1: tw.x, y1: tw.y, x2: o.x, y2: o.y, target: o.id });
          this.damage(o, st.dmg, 'phys');
        }
      }
    } else if (tw.kind === 'shaseng') {
      if (t < tw.cd) return;
      const st = SHASENG.tiers[tw.tier]!;
      const e = this.pickTarget(tw.x, tw.y, st.range, false);
      if (!e) return;
      tw.cd = t + st.interval;
      tw.firedAt = t;
      tw.aimX = e.x;
      tw.aimY = e.y;
      // aim where the target will be when the shell lands
      let ax = e.x;
      let ay = e.y;
      const held = e.heldBy !== 0 || t < e.pauseUntil;
      if (!held) {
        const q = e.path.at(e.d + e.def.speed * SHASENG.flight);
        ax = q.x - q.dy * e.lat;
        ay = q.y + q.dx * e.lat;
      }
      this.shells.push({ tower: tw.id, fromX: tw.x, fromY: tw.y, x: ax, y: ay, launched: t, lands: t + SHASENG.flight, dmg: st.dmg, splash: st.splash, sandSlow: st.sandSlow });
      this.events.push({ e: 'throw', x: tw.x, y: tw.y });
    } else if (tw.kind === 'dragon') {
      if (t < tw.cd) return;
      const st = DRAGON.tiers[tw.tier]!;
      const first = this.pickTarget(tw.x, tw.y, st.range, true);
      if (!first) return;
      tw.cd = t + st.interval;
      tw.firedAt = t;
      tw.aimX = first.x;
      tw.aimY = first.y;
      const hit = new Set<number>();
      let cur: Enemy | undefined = first;
      let fx = tw.x;
      let fy = tw.y;
      let dmg: number = st.dmg;
      for (let i = 0; i <= st.bounces && cur; i++) {
        hit.add(cur.id);
        this.events.push({ e: 'strike', kind: 'dragon', x1: fx, y1: fy, x2: cur.x, y2: cur.y, target: cur.id });
        if (!(cur.slowUntil > t && cur.slow > DRAGON.slow)) {
          // a stronger slow already on it (the chant) is left to run out
          cur.slow = DRAGON.slow;
          cur.slowUntil = t + DRAGON.slowSeconds;
          cur.slowBy = 'water';
        }
        fx = cur.x;
        fy = cur.y;
        this.damage(cur, dmg, 'magic');
        dmg *= DRAGON.falloff;
        let next: Enemy | undefined;
        let nd: number = DRAGON.bounceRadius;
        for (const o of this.enemies) {
          if (hit.has(o.id) || !this.targetable(o)) continue;
          const d = Math.hypot(o.x - fx, o.y - fy);
          if (d <= nd) {
            nd = d;
            next = o;
          }
        }
        cur = next;
      }
    }
  }

  private updateShells(): void {
    const t = this.time;
    const landed = this.shells.filter((s) => s.lands <= t);
    if (!landed.length) return;
    this.shells = this.shells.filter((s) => s.lands > t);
    for (const s of landed) {
      this.events.push({ e: 'boom', x: s.x, y: s.y, r: s.splash, sand: s.sandSlow > 0 });
      for (const e of this.enemies) {
        if (!e.alive || e.def.flying || !e.revealed) continue;
        if (Math.hypot(e.x - s.x, e.y - s.y) <= s.splash + e.def.radius * 0.5) this.damage(e, s.dmg, 'phys');
      }
      if (s.sandSlow > 0) this.zones.push({ kind: 'sand', x: s.x, y: s.y, r: s.splash, until: t + SHASENG.sandSeconds, slow: s.sandSlow, dps: 0 });
    }
    // burning patches hurt soldiers
    for (const z of this.zones) {
      if (z.kind !== 'fire') continue;
      for (const s of this.soldiers) if (s.alive && Math.hypot(s.x - z.x, s.y - z.y) <= z.r) this.hurtSoldier(s, z.dps * DT);
    }
  }

  // ------------------------------------------------------------------------------------------- damage

  damage(e: Enemy, amount: number, type: DamageType): void {
    const t = this.time;
    if (!e.alive || t < e.invulnUntil) return;
    if (type === 'phys' && e.def.trait === 'dodge' && this.rng.next() < 0.2) {
      this.events.push({ e: 'miss', x: e.x, y: e.y });
      return;
    }
    let k = type === 'phys' ? 1 - e.def.armor : type === 'magic' ? 1 - e.def.mres : 1;
    e.hp -= amount * k;
    e.flashUntil = t + 0.08;
    if (e.hp > 0 && e.hp <= e.maxHp / 2 && !e.summoned) {
      if (e.def.trait === 'bullShift' && e.def.next) {
        e.summoned = true;
        e.def = enemyDef(e.def.next);
        this.unhold(e);
        this.events.push({ e: 'shift', kind: e.def.id, x: e.x, y: e.y });
      } else if (e.def.trait === 'goldLight') {
        e.summoned = true;
        for (let i = 0; i < 2; i++) this.spawn('sister', e.pathIndex, Math.max(0, e.d - 0.8 - i * 0.6));
        this.events.push({ e: 'shift', kind: 'summon', x: e.x, y: e.y });
      }
    }
    if (e.hp <= 0) this.kill(e);
  }

  private kill(e: Enemy): void {
    const gold = Math.round(e.def.bounty * this.goldMul);
    this.gold += gold;
    this.events.push({ e: 'die', x: e.x, y: e.y, kind: e.def.id, gold, id: e.id });
    const summonSkeletons = () => {
      for (let i = 0; i < 4; i++) this.spawn('skeleton', e.pathIndex, Math.max(0, e.d - 0.4 - i * 0.5));
    };
    switch (e.def.trait) {
      case 'baiguFlee':
        e.alive = false;
        this.unhold(e);
        summonSkeletons();
        this.events.push({ e: 'shift', kind: 'flee', x: e.x, y: e.y });
        return;
      case 'baiguShift':
        if (e.def.next) {
          e.def = enemyDef(e.def.next);
          e.hp = e.maxHp = e.def.hp * this.hpMul;
          e.invulnUntil = this.time + 1.5;
          this.unhold(e);
          summonSkeletons();
          this.events.push({ e: 'shift', kind: e.def.id, x: e.x, y: e.y });
          return;
        }
        break;
      case 'lavaPit':
        this.zones.push({ kind: 'fire', x: e.x, y: e.y, r: 0.8, until: this.time + 3, slow: 0, dps: 10 });
        break;
      default:
        break;
    }
    e.alive = false;
    this.unhold(e);
  }
}
