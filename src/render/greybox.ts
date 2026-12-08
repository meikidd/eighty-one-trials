import { FIELD, PAD_RADIUS, ROAD_HALF } from '../data/levels';
import type { Enemy, Game, GameEvent, Tower } from '../sim/game';
import { SPELLS } from '../data/spells';
import { towerInterval } from '../data/towers';
import type { SpellId, TowerKind, Vec } from '../sim/types';
import { atlas, type Anim } from './atlas';
import { GLOW, RING, type ShapeBatch } from './batch';
import { K, PPU, mapX, mapY } from './view';

/**
 * Placeholder art for P2: every unit is a coloured shape, readable at a glance. Replaced by sprites in P3, but the
 * layering rules stay: quiet ground, brightest road, plain pads, saturated heroes, cool-coloured demons.
 */
export const TOWER_COLOR: Record<TowerKind, number> = { wukong: 0xe8a317, bajie: 0xe98fa5, shaseng: 0x5d82b5, dragon: 0xf2f6ff };

interface Fx {
  ev: GameEvent;
  born: number;
  life: number;
  /** Sprite animation played for this event, if there is art for it. */
  anim?: string;
  /** Effect width in metres (effects) or 0 (characters, drawn at their packed size). */
  width?: number;
  /** Height of the effect's centre above the ground, metres. */
  lift?: number;
  /** Drawn by its own code in effects(): the dragon's water jet (from `from`, map px, to the enemy it follows),
   *  Guanyin's vase pouring onto the event's point, her lotus circle on the ground, the chant's rings round Tang,
   *  the fan's gale sweeping out from Tang over the whole map. */
  kind?: 'jet' | 'vase' | 'lotus' | 'chant' | 'gale';
  from?: { x: number; y: number };
  /** The fan: which way it blows (radians on the ground, from Tang) and how wide the gale is (half-angle). */
  aim?: { angle: number; half: number };
  /** Enemy it stays on while that enemy lives (a hit effect moves with the demon it hit), and where it last was. */
  follow?: number;
  at?: { x: number; y: number };
  /** centre: centred `lift` above the ground; feet: its bottom edge `lift` above the ground; base: the bottom of its
   *  first frame (where a burst starts, below any spray that flies lower later) `lift` above the ground; ground:
   *  centred, drawn under the units. */
  anchor?: Anchor;
  /** Loop these frames (ping-pong) until the last frames' worth of `life`, which play out the ending. */
  hold?: [number, number];
  /** Mirror it horizontally (hit effects face the side the blow came from). */
  flip?: boolean;
  /** How opaque it is at most (default 1). */
  alpha?: number;
}

type Anchor = 'centre' | 'feet' | 'base' | 'ground';

/** Per-event effect sprites: animation, default width in metres, lift in metres, anchor. */
const FX: Record<string, readonly [string, number, number, Anchor]> = {
  boom: ['fx-boom', 0, 0, 'ground'],
  spark: ['fx-spark', 1.5, 0, 'base'],
  splash: ['fx-splash', 1.5, 0, 'base'],
  coin: ['fx-coin', 0.55, 0.9, 'centre'],
  ganlu: ['fx-ganlu', 0, -0.3, 'feet'],
  smoke: ['fx-smoke', 1.6, 0.5, 'centre'],
  freeze: ['fx-freeze', 0, 0, 'ground'],
  wind: ['fx-wind', 0, 0.6, 'centre'],
  web: ['fx-web', 1.4, 0.7, 'centre'],
  goldlight: ['fx-goldlight', 0, 0.6, 'centre'],
  vent: ['fx-vent', 1.4, 0.9, 'centre'],
};

const BUG_SKINS = ['bug-bee', 'bug-dragonfly', 'bug-beetle'];

/** Frame of a held effect: play in to `to`, ping-pong over [from, to], then play the frames after `to` to end on time. */
function holdFrame(age: number, life: number, fps: number, n: number, [from, to]: [number, number]): number {
  const outro = (n - 1 - to) / fps;
  if (age >= life - outro) return Math.min(n - 1, to + 1 + Math.floor((age - (life - outro)) * fps));
  const i = Math.floor(age * fps);
  if (i <= to) return i;
  const span = to - from;
  const p = (i - to) % (span * 2);
  return p <= span ? to - p : from + (p - span);
}

/** Sprite base name of an enemy (bugs get one of three skins by id). */
function enemyArt(kind: string, id: number): string {
  return kind === 'bug' ? BUG_SKINS[id % 3]! : kind;
}

export interface Highlight {
  pad?: number;
  tower?: number;
  /** Range ring to show, in metres, centred on the selected pad or tower. */
  range?: number;
  /** Aim circle following the pointer: a spell's (drawn with its painted ring where packed), or Bajie's rally point. */
  aim?: { x: number; y: number; r: number; ok: boolean; spell?: SpellId };
}

const R = PPU; // metres -> px horizontally
// demons' paths start a metre outside the field, which the painted border now shows: they fade in over this many
// metres of road, as if coming out of the dark
const ENTER = 1.5;
// the fan (fx-fan-play): how long it is shown, its width in metres, where Tang Sanzang's hand holds it (how far out
// from him the way it blows, and how high, metres: he sits 2.7 m tall), where the handle is held (fraction of its
// box) and which way its leaf points from there in the art (radians, screen)
const FAN_SWING = 0.9;
const FAN_WIDTH = 4.8;
const FAN_HAND: [number, number] = [0.6, 1.8];
const FAN_PIVOT: [number, number] = [0.113, 0.826];
const FAN_LEAF = -0.68;
// the fan's gale: how many whirlwinds, how wide the fan they spread in (half-angle, radians), how long they fade
// out for after the demons land (they fade in over SPELLS.fan.blowDelay, while the demons stand), and so how long
// it lasts in all
const GALE_TWISTERS = 22;
const GALE_HALF = 0.8;
const GALE_FADE_OUT = 0.2;
const GALE_LIFE = SPELLS.fan.blowDelay + SPELLS.fan.blowSeconds + GALE_FADE_OUT;
// a whirlwind's width at size 1, metres (the art is about 1.25 times as tall as it is wide)
const TWISTER_WIDTH = 1.6;
// one whirlwind: how far it runs outward while the demons are blown back (m), how fast its spin loop plays (frames/s)
const TWISTER_RUN = 3.5;
const TWISTER_FPS = 24;
// tier III Bajie's slash (fx-slash-play): width, how far in front of him and how high its centre is, metres
/** Heroes stand this high above their pad's centre (metres). */
const HERO_LIFT = 0.05;
/**
 * Where each tower character stands on its pad: [right, forward] metres from the pad's centre to the drawing's anchor,
 * so that the middle of its feet (the horses' four hooves, the dragon's lotus seat) is on the centre. Sprites are
 * anchored at their lowest point, the front foot or a staff's tip, about a quarter of a metre in front of where the
 * figure stands, which put every hero towards the back of its pad. Measured on each idle's first frame (the centre of
 * its lowest sixth) and checked by eye; mirrored with the sprite when it faces left. An entry for one animation
 * (`<character>-<action>`) overrides the character's: the horses rear up on their hind hooves to spit backwards, so
 * that animation is anchored far behind the middle of the body, and is centred on the body instead. The dragon's lotus
 * seat sits further forward than measured, chosen by the user from screenshots: its front edge on the top face's front rim.
 */
const STAND: Record<string, readonly [number, number]> = {
  'wukong-1': [0.04, 0.22],
  'wukong-2': [0.11, 0.23],
  'wukong-3': [0.11, 0.3],
  'shaseng-1': [0.05, 0.23],
  'shaseng-2': [0.05, 0.24],
  'shaseng-3': [0.08, 0.27],
  'dragon-1': [-0.02, 0.21],
  'dragon-1-attack-back': [-0.42, 0.21],
  'dragon-2': [-0.13, 0.25],
  'dragon-2-attack-back': [-0.29, 0.25],
  'dragon-3': [0.01, 0.68],
  // Bajie's banner: its pole's foot, a little forward of the face's centre so the stone base sits on the face
  'bajie-1': [0, 0.2],
  'bajie-2': [0, 0.2],
  'bajie-3': [0, 0.2],
};

/** Where a tower's character is drawn in one of its animations (the sprite's anchor, map px): its pad's centre moved
 *  by STAND. */
function standAt(t: Tower, flip: boolean, action: 'idle' | 'attack' | 'attack-back' = 'idle'): { x: number; y: number } {
  const key = `${t.kind}-${t.tier + 1}`;
  const [dx, dy] = STAND[`${key}-${action}`] ?? STAND[key] ?? [0, 0];
  return { x: mapX(t.x + (flip ? -dx : dx)), y: mapY(t.y + dy, HERO_LIFT) };
}
/** A painted aiming ring's inside: how far out the wash of its colour reaches (share of the ring's outer radius, so it
 *  ends under the band) and how strong it is. */
const AIM_FILL_R = 0.92;
const AIM_FILL = 0.28;
/** Where the band of the range ring's picture runs (between its petals), as a share of the picture's half-width: the
 *  range is drawn to the band, not to the petal tips. */
const RANGE_BAND = 0.866;
const RANGE_ALPHA = 0.85;
/** The selection ring's picture across the pad's top face, as a share of the face. */
const SELECT_SIZE = 1.0;
/** Ghost fires round a disguised demon: how far out they circle (metres, at least), how fast (radians a second), how
 *  wide each is drawn (metres). */
const GHOST_ORBIT = 0.42;
const GHOST_SPIN = 1.6;
const GHOST_WIDTH = 0.46;
/** Width of the slow marks under a demon, in multiples of its radius: the water puddle, the chant's lotus. */
const PUDDLE_SIZE = 5;
const LOTUS_SIZE = 4.5;
const clamp01 = (v: number): number => Math.min(1, Math.max(0, v));
/** The freeze seal on the ground: see-through, so it lies on the ground rather than over it. */
const FREEZE_SEAL_ALPHA = 0.6;
const SLASH_WIDTH = 1.9;
const SLASH_AHEAD = 0.75;
const SLASH_LIFT = 0.75;

export class Greybox {
  private fx: Fx[] = [];
  private now = 0;
  private lastLeak = -99;
  /** Where Tang Sanzang is drawn on the painted map (the middle of its terrace), or null on the greybox ground, where
   *  he is drawn at his own point. Effects that start from him (the chant, the fan) start here too. */
  private seat: Vec | null = null;
  /** Last seen soldier positions, to tell walking from standing and which way they face. */
  private seen = new Map<number, { x: number; y: number; movedAt: number; flip: boolean }>();
  /** When each slowed demon's slow mark appeared, and by what (game time), so it can open and fade in. */
  private slowSince = new Map<number, { at: number; by: Enemy['slowBy'] }>();

  /** Take a step's events (simulation coordinates) for the effects layer. */
  push(events: readonly GameEvent[], now: number, g: Game): void {
    const add = (ev: GameEvent, life: number, anim?: string, width = 0, lift = 0, anchor: Anchor = 'centre') => {
      if (anim && atlas.has(anim)) this.fx.push({ ev, born: now, life: atlas.duration(anim), anim, width, lift, anchor });
      else this.fx.push({ ev, born: now, life });
    };
    const play = (ev: GameEvent, k: string, fallback: number, width?: number, lift?: number) => {
      const [name, w, l, anchor] = FX[k]!;
      add(ev, fallback, `${name}-play`, width ?? w, lift ?? l, anchor);
    };
    for (const ev of events) {
      switch (ev.e) {
        case 'die':
          add(ev, 0.5, `${enemyArt(ev.kind, ev.id)}-die`);
          if (ev.gold > 0) play({ e: 'hit', x: ev.x, y: ev.y }, 'coin', 0);
          break;
        case 'fall': {
          const t = g.towers.find((x) => x.id === ev.tower);
          add(ev, 0.4, ev.tower === 0 ? 'clone-die' : ev.hero ? `bajie-${(t?.tier ?? 0) + 1}-die` : 'soldier-die');
          break;
        }
        case 'strike': {
          // a hit: as wide as the target is big, standing on its feet (or under a flyer's body) and moving with it.
          // The spark bursts away from its crescent trail, drawn on its right, so the trail goes on the side away
          // from the tower and the burst flies on with the blow; the splash's jet comes in from its left, from the tower.
          const e = g.enemies.find((x) => x.id === ev.target);
          const w = 1.2 + (e ? e.def.radius : 0.3) * 2;
          if (ev.kind === 'dragon' && atlas.has('fx-waterjet-play')) {
            // the jet leaves the dragon's mouth (or, bouncing on, the demon it last hit) and hits the target's body
            const t = g.towers.find((x) => x.kind === 'dragon' && x.x === ev.x1 && x.y === ev.y1);
            const from = (t && this.mouth(t)) ?? { x: mapX(ev.x1), y: mapY(ev.y1, 0.5) };
            this.fx.push({ ev, born: now, life: 0.3, anim: 'fx-waterjet-play', kind: 'jet', from, follow: ev.target, lift: e?.def.flying ? 1.3 : 0.4 });
          }
          play(ev, ev.kind === 'dragon' ? 'splash' : 'spark', 0.12, w, e?.def.flying ? 1.6 - w * 0.4 : 0);
          const f = this.fx[this.fx.length - 1]!;
          f.follow = ev.target;
          if (f.anim) f.flip = ev.x1 > ev.x2;
          break;
        }
        case 'boom':
          play(ev, 'boom', 0.35, ev.r * 2.2);
          break;
        case 'cast':
          if (ev.spell === 'ganlu') {
            // a faint lotus circle lies on the ground for the whole spell; above the target the vase gathers light at
            // its mouth, tilts and pours, the dew landing when the sim lands it
            const s = SPELLS.ganlu;
            if (atlas.has('fx-lotus-play')) this.fx.push({ ev, born: now, life: s.delay + s.pause + 0.4, anim: 'fx-lotus-play', kind: 'lotus', width: ev.r * 2.1, anchor: 'ground' });
            if (atlas.has('fx-vase-play')) this.fx.push({ ev, born: now, life: s.delay + 0.65, anim: 'fx-vase-play', kind: 'vase' });
            else play(ev, 'ganlu', 0.8, ev.r * 2.0);
          } else if (ev.spell === 'chant') {
            // golden lotus rings spread from Tang Sanzang over the field
            if (atlas.has('fx-chant-play')) this.fx.push({ ev: this.atSeat(ev), born: now, life: 2.2, anim: 'fx-chant-play', kind: 'chant', anchor: 'ground' });
            else add(this.atSeat(ev), 0.8);
          }
          else if (ev.spell === 'clones') play(ev, 'smoke', 0.8);
          else if (ev.spell === 'freeze') {
            // the seal lies on the ground for as long as the demons stay frozen
            play(ev, 'freeze', SPELLS.freeze.seconds, ev.r * 2.1);
            const f = this.fx[this.fx.length - 1]!;
            if (f.anim) {
              f.life = SPELLS.freeze.seconds;
              f.hold = [2, 4];
              f.alpha = FREEZE_SEAL_ALPHA;
            }
          }
          else if (ev.spell === 'fan') {
            // the fan swings beside Tang Sanzang, a gale sweeps out over the whole map, and every demon it carries
            // back kicks up dust as it goes
            const aim = this.fanAim();
            const at = this.atSeat(ev);
            this.fx.push({ ev: at, born: now, life: FAN_SWING, kind: 'gale', anim: 'fanswing', aim });
            this.fx.push({ ev: at, born: now, life: GALE_LIFE, kind: 'gale', anim: 'gale', aim });
            for (const e of g.enemies) {
              if (!e.alive || e.def.flying || !atlas.has('fx-smoke-play')) continue;
              this.fx.push({ ev: { e: 'hit', x: e.x, y: e.y }, born: now, life: SPELLS.fan.blowDelay + SPELLS.fan.blowSeconds + 0.3, anim: 'fx-smoke-play', width: 1.3, lift: 0.25, follow: e.id });
            }
          } else add(ev, 0.8);
          break;
        case 'ability':
          play(ev, ev.kind === 'goldLight' ? 'goldlight' : 'wind', 0.7, ev.r * 2);
          break;
        case 'shift':
          play(ev, 'smoke', 0.35, 2.0);
          break;
        case 'web':
          play(ev, 'web', 0.35);
          break;
        case 'vent':
          play(ev, 'vent', 1.0);
          break;
        case 'leak':
          this.lastLeak = now;
          break;
        case 'reveal':
          add(ev, 0.6);
          break;
        default:
          add(ev, 0.35);
      }
    }
    if (this.fx.length > 600) this.fx.splice(0, this.fx.length - 600);
  }

  /** `map`: the level's painted map, when it is showing under the batch: the ground, road and Tang Sanzang's terrace
   *  are already there, and he is drawn in the middle of the terrace (its `seat`). */
  draw(b: ShapeBatch, g: Game, now: number, alpha: number, hl: Highlight, map: { seat: Vec; bordered: boolean } | null = null): void {
    this.now = now;
    const painted = map !== null;
    this.seat = map?.seat ?? null;
    const seat = this.seat ?? g.tang;
    this.fx = this.fx.filter((f) => now - f.born < f.life);
    const lv = g.level;

    // ground and road
    if (!painted) b.rect(0, 0, FIELD.w * PPU, FIELD.h * PPU * K, lv.ground);
    for (const path of painted ? [] : g.paths) {
      const pts = path.pts;
      for (let i = 0; i < pts.length - 1; i++) {
        const a = pts[i]!;
        const c = pts[i + 1]!;
        b.line(mapX(a.x), mapY(a.y), mapX(c.x), mapY(c.y), ROAD_HALF * 2 * PPU * 0.86, lv.road, 1);
      }
      for (const p of pts) b.ellipse(mapX(p.x), mapY(p.y), ROAD_HALF * R, ROAD_HALF * R * K, lv.road);
    }
    // vents: the pit worked into the road (tools/pack.py), drawn put out, with its hot twin over it: the glow breathes,
    // flares up over the second before an eruption, and dies when the fan quenches them, smoking, coming back over the
    // last second before they relight
    const vent = atlas.anim(`vent-${lv.id}`);
    const ventOut = atlas.anim(`vent-${lv.id}-out`);
    const off = g.ventsOffUntil - g.time;
    const outFor = SPELLS.fan.ventsOff - off;
    const heat = off > 0 ? Math.max(clamp01(1 - outFor / 0.5), clamp01(1 - off / 1.2)) : 1;
    const toNext = g.ventIn();
    const warn = toNext < 1 && g.time + toNext >= g.ventsOffUntil ? 1 - toNext : 0;
    const smoke = off > 0 ? atlas.anim('fx-smoke-play') : undefined;
    for (const v of lv.vents ?? []) {
      if (!vent || !ventOut) {
        b.ellipse(mapX(v.x), mapY(v.y), 0.6 * R, 0.6 * R * K, off > 0 ? 0x5a4a40 : 0x8a2a14, 0.9);
        continue;
      }
      const rx = vent.w / atlas.scale / 2;
      const ry = vent.h / atlas.scale / 2;
      this.flat(b, ventOut, mapX(v.x), mapY(v.y), rx, ry);
      if (heat > 0) this.flat(b, vent, mapX(v.x), mapY(v.y), rx, ry, heat * (0.8 + 0.2 * Math.sin(now * 2.2 + v.x)));
      if (warn > 0) {
        const flicker = warn * (0.75 + 0.25 * Math.sin(now * 18 + v.x));
        b.ellipse(mapX(v.x), mapY(v.y), 0.62 * R, 0.62 * R * K, 0xff6a14, flicker * 0.75, GLOW);
        b.ellipse(mapX(v.x), mapY(v.y), 0.32 * R, 0.32 * R * K, 0xffd060, flicker * 0.6, GLOW);
      }
      if (smoke) {
        const fi = Math.floor(outFor * 5 + v.x) % smoke.frames.length;
        this.drawFx(b, smoke, fi, v.x, v.y, 1.1, 0.35 + 0.08 * Math.sin(now * 1.3 + v.y), (outFor < 0.8 ? 0.6 : 0.3) * clamp01(off / 0.6));
      }
    }
    // zones
    for (const z of g.zones) {
      const a = atlas.anim(z.kind === 'sand' ? 'fx-sand-play' : 'fx-fire-play');
      if (a) this.drawFx(b, a, Math.floor(this.now * a.fps + z.x * 7) % a.frames.length, z.x, z.y, z.r * 2.2, z.kind === 'fire' ? 0.35 : 0.05, 0.9);
      else b.ellipse(mapX(z.x), mapY(z.y), z.r * R, z.r * R * K, z.kind === 'sand' ? 0xb79a62 : 0xff6a1a, z.kind === 'sand' ? 0.45 : 0.55);
    }
    // Tang Sanzang's seat (on a painted map he sits on its terrace)
    if (!painted) b.ellipse(mapX(seat.x), mapY(seat.y), 1.1 * R, 1.1 * R * K, 0xf2c14e, 0.25 + 0.5 * (g.zen / g.zenMax));
    const startled = now - this.lastLeak < 1.6 || g.zen / g.zenMax < 0.25;
    const tangAnim = atlas.anim(startled ? 'tang-startled' : 'tang-meditate') ?? atlas.anim('tang-meditate');
    if (!tangAnim) {
      b.ellipse(mapX(seat.x), mapY(seat.y, 0.5), 0.42 * R, 0.42 * R, 0xc8502c);
      b.ellipse(mapX(seat.x), mapY(seat.y, 0.95), 0.2 * R, 0.2 * R, 0xf1d9b0);
    }

    // pads: the level's stone platform, its top face on the pad's ground point; a selected one lightens; the selected
    // pad, or the selected hero's, has the selection ring on its top face, drawn here so the hero stands over it
    const padArt = atlas.anim(`pad-${lv.id}`);
    const sel = hl.tower !== undefined ? g.towers.find((t) => t.id === hl.tower) : undefined;
    g.pads.forEach((p, i) => {
      const lit = hl.pad === i;
      const ringed = lit || sel?.pad === i;
      if (padArt?.top) {
        this.drawAnim(b, padArt, 0, mapX(p.x), mapY(p.y), false, 1, lit ? 0.22 : 0);
        if (ringed) this.padRing(b, padArt, p.x, p.y, 1);
        return;
      }
      b.ellipse(mapX(p.x), mapY(p.y), PAD_RADIUS * R, PAD_RADIUS * R * K, 0x9a958a, 1);
      b.ellipse(mapX(p.x), mapY(p.y), PAD_RADIUS * R, PAD_RADIUS * R * K, ringed ? 0xffe08a : 0x5e5a52, 1, RING);
    });

    // range ring: the painted one laid flat, its band on the range, over a faint wash
    const anchor = sel ?? (hl.pad !== undefined ? g.pads[hl.pad] : undefined);
    if (anchor && hl.range) {
      const ring = atlas.anim('ring-range');
      const rx = hl.range * R;
      b.ellipse(mapX(anchor.x), mapY(anchor.y), rx, rx * K, 0xffffff, 0.08);
      if (ring) this.flat(b, ring, mapX(anchor.x), mapY(anchor.y), rx / RANGE_BAND, (rx / RANGE_BAND) * K, RANGE_ALPHA);
      else b.ellipse(mapX(anchor.x), mapY(anchor.y), rx, rx * K, 0xffffff, 0.5, RING);
    }
    if (sel && sel.kind === 'bajie') b.ellipse(mapX(sel.rallyX), mapY(sel.rallyY), 0.35 * R, 0.35 * R * K, 0xe98fa5, 0.9, RING);

    // effects lying on the ground (the freeze seal, shell craters) go under everyone
    this.effects(b, g, true);
    // while the chant wards the towers against webs, a faint gold ring round each one's pad (fading in quickly,
    // out over the last half second)
    const ward = g.wardUntil - (g.time + alpha / 60);
    if (ward > 0) {
      const a = 0.55 * Math.min(1, (SPELLS.chant.seconds - ward) / 0.25) * Math.min(1, ward / 0.5);
      for (const t of g.towers) {
        b.ellipse(mapX(t.x), mapY(t.y), PAD_RADIUS * R * 1.05, PAD_RADIUS * R * K * 1.05, 0xffd76a, a * 0.35, GLOW);
        b.ellipse(mapX(t.x), mapY(t.y), PAD_RADIUS * R * 1.05, PAD_RADIUS * R * K * 1.05, 0xffe9a0, a, RING);
      }
    }

    // shadows first, then bodies sorted by depth
    type D = { y: number; f: () => void };
    const list: D[] = [];
    if (tangAnim) list.push({ y: seat.y, f: () => void this.drawAnim(b, tangAnim, Math.floor(now * tangAnim.fps) % tangAnim.frames.length, mapX(seat.x), mapY(seat.y), false) });
    for (const t of g.towers) {
      // with Bajie's art, he is always drawn as a unit; the platform keeps only its banner
      const out = t.kind === 'bajie' && (atlas.has('bajie-1-walk') || g.soldiers.some((s) => s.tower === t.id && s.hero && s.alive));
      list.push({ y: t.y + (STAND[`${t.kind}-${t.tier + 1}`]?.[1] ?? 0), f: () => (this.towerSprite(b, g, t) ? undefined : this.tower(b, t.kind, t.x, t.y, t.tier, out, g.time < t.disabledUntil, t.webbed, t.id === hl.tower)) });
    }
    if (this.slowSince.size > 64) {
      const ids = new Set(g.enemies.map((e) => e.id));
      for (const id of this.slowSince.keys()) if (!ids.has(id)) this.slowSince.delete(id);
    }
    for (const e of g.enemies) {
      const fly = e.def.flying ? 1.6 : 0;
      const v = Math.min(1, Math.max(0, e.d / ENTER));
      const vis = v * v * (3 - 2 * v);
      if (vis <= 0) continue;
      const painted = atlas.has(`${enemyArt(e.def.id, e.id)}-walk`);
      // a disguised demon's tell without its art: its shadow is cold blue and larger than its body (with art, the
      // ghost fires round it are the tell)
      if (!e.revealed && !painted) b.ellipse(mapX(e.x), mapY(e.y), e.def.radius * R * 1.6, e.def.radius * R * 0.75, 0x2f6f9f, 0.55 * vis);
      else b.ellipse(mapX(e.x), mapY(e.y), e.def.radius * R * 1.1, e.def.radius * R * 0.5, 0x000000, 0.28 * vis);
      if (painted) this.slowMark(b, g, e, vis);
      list.push({
        y: e.y,
        f: () => {
          const art = enemyArt(e.def.id, e.id);
          const walk = atlas.anim(`${art}-walk`);
          if (walk) {
            const q = e.path.at(e.d);
            const frozen = g.time < e.frozenUntil;
            const stiff = frozen || e.blow !== undefined; // blown back: stiff, feet off the beat
            const fighting = e.heldBy !== 0 || g.time < e.pauseUntil;
            const anim = (fighting && atlas.anim(`${art}-attack`)) || (q.dy < -0.3 && atlas.anim(`${art}-walk-back`)) || walk;
            const fi = stiff ? 0 : Math.floor(this.now * anim.fps + e.id * 3) % anim.frames.length;
            const tall = walk.ay / atlas.scale / PPU; // metres from its feet to the top of its box
            if (!e.revealed) this.ghostFires(b, e, tall, fly, vis, false);
            const top = this.drawAnim(b, anim, fi, mapX(e.x), mapY(e.y, fly), q.dx < -0.2, (e.revealed ? 1 : 0.8) * vis, g.time < e.flashUntil ? 0.8 : 0);
            if (!e.revealed) this.ghostFires(b, e, tall, fly, vis, true);
            const w = walk.w / atlas.scale;
            const mid = (mapY(e.y, fly) + top) / 2;
            if (frozen) b.ellipse(mapX(e.x), mid, w * 0.45, w * 0.45, 0xffe08a, 0.8 * vis, RING);
            if (e.hp < e.maxHp && e.def.role !== 'boss') this.bar(b, mapX(e.x), top - 12, 40, e.hp / e.maxHp);
            return;
          }
          const r = e.def.radius * R;
          const cy = mapY(e.y, fly + e.def.radius);
          const hidden = !e.revealed;
          const boss = e.def.role === 'boss';
          b.ellipse(mapX(e.x), cy, r + 3, r + 3, boss ? 0xffd24a : 0x14161c, vis);
          b.ellipse(mapX(e.x), cy, r, r, g.time < e.flashUntil ? 0xffffff : hidden ? 0xd9c7a8 : e.def.color, (hidden ? 0.75 : 1) * vis);
          // eyes: cold glow, the demon tell
          b.ellipse(mapX(e.x) - r * 0.3, cy - r * 0.15, r * 0.16, r * 0.16, hidden ? 0x7fd6ff : 0x9ff0ff, (hidden ? 0.5 : 1) * vis);
          b.ellipse(mapX(e.x) + r * 0.3, cy - r * 0.15, r * 0.16, r * 0.16, hidden ? 0x7fd6ff : 0x9ff0ff, (hidden ? 0.5 : 1) * vis);
          if (g.time < e.frozenUntil) {
            b.ellipse(mapX(e.x), cy, r + 7, r + 7, 0xffe08a, 0.9, RING);
            b.ellipse(mapX(e.x), cy, r, r, 0xffe08a, 0.25);
          }
          if (hidden) b.ellipse(mapX(e.x), cy, r + 6, r + 6, 0x7fd6ff, 0.55 + 0.35 * Math.sin(this.now * 6), RING);
          if (g.time < e.slowUntil) b.ellipse(mapX(e.x), cy, r + 5, r + 5, 0x7fd0ff, 0.8, RING);
          if (e.hp < e.maxHp && !boss) this.bar(b, mapX(e.x), cy - r - 12, Math.max(36, r * 2), e.hp / e.maxHp);
        },
      });
    }
    const slash = atlas.anim('fx-slash-play');
    for (const s of g.soldiers) {
      if (!s.alive) continue;
      b.ellipse(mapX(s.x), mapY(s.y), 0.3 * R, 0.14 * R, 0x000000, 0.28);
      // walking or standing, and facing, from how it moved since the last frame
      const last = this.seen.get(s.id);
      const target = s.target ? g.enemies.find((e) => e.id === s.target) : undefined;
      let flip = last?.flip ?? false;
      let movedAt = last?.movedAt ?? -99;
      if (last && Math.hypot(s.x - last.x, s.y - last.y) > 1e-4) {
        movedAt = now;
        if (Math.abs(s.x - last.x) > 1e-4) flip = s.x < last.x;
      }
      if (target && now - movedAt > 0.1) flip = target.x < s.x;
      this.seen.set(s.id, { x: s.x, y: s.y, movedAt, flip });
      const st = s.tower ? g.towers.find((x) => x.id === s.tower) : undefined;
      const art = s.tower === 0 ? 'clone' : s.hero ? `bajie-${(st?.tier ?? 0) + 1}` : 'soldier';
      const walking = now - movedAt < 0.1;
      const atk = atlas.anim(`${art}-attack`);
      const fighting = !walking && !!target && Math.hypot(target.x - s.x, target.y - s.y) < 1.2 && !!atk;
      const anim = (fighting && atk) || atlas.anim(`${art}-walk`);
      list.push({
        y: s.y,
        f: () => {
          if (anim) {
            const fi = fighting ? this.blowFrame(atk!, g.time, s.cd, s.interval) : walking ? Math.floor(now * anim.fps + s.id) % anim.frames.length : 0;
            const top = this.drawAnim(b, anim, fi, mapX(s.x), mapY(s.y), flip);
            // tier III Bajie's rake leaves a curved slash of water and light, in step with its swing (the slash's
            // frames line up with the attack's: it sweeps in as the rake comes down and fades as it comes back)
            // the art's arc bows out to the left, so it is mirrored to bow out on the side he strikes
            if (fighting && art === 'bajie-3' && slash) {
              this.drawFx(b, slash, fi % slash.frames.length, s.x + (flip ? -1 : 1) * SLASH_AHEAD, s.y, SLASH_WIDTH, SLASH_LIFT, 1, !flip);
            }
            if (s.hp < s.maxHp) this.bar(b, mapX(s.x), top - 10, 34, s.hp / s.maxHp, 0x5fd16a);
            return;
          }
          const r = (s.hero ? 0.32 : 0.22) * R;
          const cy = mapY(s.y, s.hero ? 0.32 : 0.22);
          const col = s.tower === 0 ? 0xe8a317 : s.hero ? 0xe98fa5 : 0x6f9ad0;
          b.ellipse(mapX(s.x), cy, r + 3, r + 3, 0x14161c);
          b.ellipse(mapX(s.x), cy, r, r, col);
          if (s.hp < s.maxHp) this.bar(b, mapX(s.x), cy - r - 10, 34, s.hp / s.maxHp, 0x5fd16a);
        },
      });
    }
    if (this.seen.size > 200) for (const id of this.seen.keys()) if (!g.soldiers.some((s) => s.id === id && s.alive)) this.seen.delete(id);
    list.sort((a, c) => a.y - c.y);
    for (const d of list) d.f();

    // shells in flight
    for (const s of g.shells) {
      const k = Math.min(1, Math.max(0, (g.time + alpha / 60 - s.launched) / (s.lands - s.launched)));
      const x = s.fromX + (s.x - s.fromX) * k;
      const y = s.fromY + (s.y - s.fromY) * k;
      const h = 0.9 + Math.sin(k * Math.PI) * 1.6;
      b.ellipse(mapX(x), mapY(y), 0.18 * R, 0.08 * R, 0x000000, 0.3);
      b.ellipse(mapX(x), mapY(y, h), 0.16 * R, 0.16 * R, 0xc9b48a);
    }

    // without a painted border round the field, mask everything outside it (entrances start off the edge); with one,
    // the border shows and the demons fade in as they come out of it
    if (!map?.bordered) {
      const W = FIELD.w * PPU;
      const H = FIELD.h * PPU * K;
      const F = 20000;
      b.rect(-F, -F, W + 2 * F, F, 0x0e1116);
      b.rect(-F, H, W + 2 * F, F, 0x0e1116);
      b.rect(-F, 0, F, H, 0x0e1116);
      b.rect(W, 0, F, H, 0x0e1116);
    }
    // effects in the air may rise above the map's edge (the dew falls from the sky)
    this.effects(b, g, false);
    if (hl.aim) {
      const { x, y, r, ok, spell } = hl.aim;
      const ring = spell && atlas.anim(`aim-${spell}`);
      const rx = Math.max(r, 0.4) * R;
      if (ring) {
        // the painted ring laid flat on the ground, its inside washed with its own colour (red where it cannot go)
        b.ellipse(mapX(x), mapY(y), rx * AIM_FILL_R, rx * AIM_FILL_R * K, ok ? ring.tint! : 0xff6a5a, ok ? AIM_FILL : 0.22);
        this.flat(b, ring, mapX(x), mapY(y), rx, rx * K, ok ? 1 : 0.5);
      } else {
        const col = ok ? 0x9fe6ff : 0xff6a5a;
        b.ellipse(mapX(x), mapY(y), rx, rx * K, col, 0.15);
        b.ellipse(mapX(x), mapY(y), rx, rx * K, col, 0.8, RING);
      }
    }
  }

  /** Draw one frame of an animation standing at (x, y) map px; returns the sprite's top y. */
  private drawAnim(b: ShapeBatch, a: Anim, frame: number, x: number, y: number, flip: boolean, alpha = 1, flash = 0): number {
    const k = 1 / atlas.scale;
    const f = atlas.frame(a, frame);
    const top = y - a.ay * k;
    if (flip) b.sprite(f.sheet, x - (a.w - a.ax) * k + (a.w - f.ox - f.w) * k, top + f.oy * k, f.w * k, f.h * k, f.u1, f.v0, f.u0, f.v1, alpha, flash);
    else b.sprite(f.sheet, x - a.ax * k + f.ox * k, top + f.oy * k, f.w * k, f.h * k, f.u0, f.v0, f.u1, f.v1, alpha, flash);
    return top;
  }

  /** A disguised demon's tell: three cold ghost fires circling it at its middle, bobbing and flickering, smaller and
   *  dimmer while behind it. `front` draws those passing in front of its body (drawn after it), else those behind. */
  private ghostFires(b: ShapeBatch, e: Enemy, tall: number, fly: number, vis: number, front: boolean): void {
    const fire = atlas.anim('mark-disguise');
    if (!fire) return;
    const orbit = Math.max(GHOST_ORBIT, e.def.radius * 1.35);
    for (let i = 0; i < 3; i++) {
      const a = this.now * GHOST_SPIN + (i * Math.PI * 2) / 3 + e.id;
      const depth = Math.sin(a); // > 0: on the near side
      if (depth >= 0 !== front) continue;
      const near = 0.85 + 0.15 * depth;
      const flicker = 0.78 + 0.22 * Math.sin(this.now * 7 + i * 2.1 + e.id);
      const lift = fly + tall * (0.5 + 0.08 * Math.sin(a * 2 + i));
      this.drawFx(b, fire, 0, e.x + Math.cos(a) * orbit, e.y + depth * orbit * 0.5, GHOST_WIDTH * near, lift, flicker * near * vis);
    }
  }

  /** The mark under a slowed demon, by what slowed it: a puddle of the White Dragon Horse's water at its feet, or a
   *  gold lotus of Tang's chant opening under them, breathing. It fades in as the slow takes hold, out as it runs out. */
  private slowMark(b: ShapeBatch, g: Game, e: Enemy, vis: number): void {
    if (g.time >= e.slowUntil) {
      this.slowSince.delete(e.id);
      return;
    }
    const chant = e.slowBy === 'chant';
    const mark = atlas.anim(chant ? 'mark-chant' : 'mark-water');
    if (!mark) {
      b.ellipse(mapX(e.x), mapY(e.y), e.def.radius * R * 1.2, e.def.radius * R * 1.2 * K, 0x7fd0ff, 0.8 * vis, RING);
      return;
    }
    let since = this.slowSince.get(e.id);
    if (!since || since.by !== e.slowBy) this.slowSince.set(e.id, (since = { at: g.time, by: e.slowBy }));
    const age = g.time - since.at;
    const fade = Math.min(1, age / 0.2, (e.slowUntil - g.time) / 0.3) * vis;
    const wave = Math.sin(this.now * (chant ? 2.4 : 3.1) + e.id);
    if (chant) {
      // the pale lotus alone would vanish on the pale road: a pool of warm gold light under it, breathing with it
      const open = 1 - (1 - Math.min(1, age / 0.35)) ** 2; // opens from 60 % of its size
      const w = e.def.radius * LOTUS_SIZE * (0.6 + 0.4 * open);
      b.ellipse(mapX(e.x), mapY(e.y), w * 0.6 * R, w * 0.6 * R * K, 0xffb63c, (0.42 + 0.12 * wave) * fade, GLOW);
      this.drawFx(b, mark, 0, e.x, e.y, w, 0.05, (0.92 + 0.08 * wave) * fade);
    } else {
      this.drawFx(b, mark, 0, e.x, e.y, e.def.radius * PUDDLE_SIZE * (1 + 0.03 * wave), 0, (0.88 + 0.12 * wave) * fade);
    }
  }

  /** The selection ring on a pad's top face: the painted gold fret ring, or a plain gold line without it. */
  private padRing(b: ShapeBatch, pad: Anim, x: number, y: number, alpha: number): void {
    const [rx, ry] = pad.top!;
    const k = 1 / atlas.scale;
    const ring = atlas.anim('ring-select');
    if (ring) this.flat(b, ring, mapX(x), mapY(y), rx * k * SELECT_SIZE, ry * k * SELECT_SIZE, alpha);
    else b.ellipse(mapX(x), mapY(y), rx * k * 0.96, ry * k * 0.96, 0xffe08a, alpha, RING);
  }

  /** A one-frame picture anchored at its centre, stretched over the ellipse of half-axes (rx, ry) round (x, y), map px. */
  private flat(b: ShapeBatch, a: Anim, x: number, y: number, rx: number, ry: number, alpha = 1, flash = 0): void {
    const f = atlas.frame(a, 0);
    const sx = (2 * rx) / a.w;
    const sy = (2 * ry) / a.h;
    b.sprite(f.sheet, x - a.ax * sx + f.ox * sx, y - a.ay * sy + f.oy * sy, f.w * sx, f.h * sy, f.u0, f.v0, f.u1, f.v1, alpha, flash);
  }

  /** Effect frame centred `lift` metres above ground point (x, y) metres, scaled to `width` metres. */
  private drawFx(b: ShapeBatch, a: Anim, frame: number, x: number, y: number, width: number, lift: number, alpha = 1, flip = false, anchor: Anchor = 'centre'): void {
    const f = atlas.frame(a, frame);
    const k = (width * PPU) / a.w;
    const left = mapX(x) - (a.w * k) / 2;
    const top = anchor === 'feet' ? mapY(y, lift) - a.h * k : anchor === 'base' ? mapY(y, lift) - a.ay * k : mapY(y, lift) - (a.h * k) / 2;
    if (flip) b.sprite(f.sheet, left + (a.w - f.ox - f.w) * k, top + f.oy * k, f.w * k, f.h * k, f.u1, f.v0, f.u0, f.v1, alpha);
    else b.sprite(f.sheet, left + f.ox * k, top + f.oy * k, f.w * k, f.h * k, f.u0, f.v0, f.u1, f.v1, alpha);
  }

  /** Where a spitting tower's projectile leaves its mouth (map px), in the attack it is playing now. */
  private mouth(t: Tower): { x: number; y: number } | undefined {
    const key = `${t.kind}-${t.tier + 1}`;
    const back = t.aimY < t.y - 0.5 ? atlas.anim(`${key}-attack-back`) : undefined;
    const a = back ?? atlas.anim(`${key}-attack`);
    if (!a?.mouth) return undefined;
    const k = 1 / atlas.scale;
    const flip = t.aimX < t.x - 0.1;
    const at = standAt(t, flip, back ? 'attack-back' : 'attack');
    return { x: at.x + (flip ? a.ax - a.mouth[0] : a.mouth[0] - a.ax) * k, y: at.y + (a.mouth[1] - a.ay) * k };
  }

  /** A spell cast from Tang Sanzang, moved to where he is drawn. */
  private atSeat<E extends { x: number; y: number }>(ev: E): E {
    return this.seat ? { ...ev, x: this.seat.x, y: this.seat.y } : ev;
  }

  /** Which way the fan blows: out to the left of Tang Sanzang (who sits at the right-hand end of the road), in a
   *  fan wide enough to cover the map. */
  private fanAim(): { angle: number; half: number } {
    return { angle: Math.PI, half: GALE_HALF };
  }

  /** The fan itself, in Tang Sanzang's hand: swung from behind him out towards the demons, its leaf ending up
   *  pointing the way the gale blows. The art's own frames flex the leaf; the big arc is turned here. */
  private fanSwing(b: ShapeBatch, f: Fx): void {
    const a = atlas.anim('fx-fan-play');
    const ev = f.ev;
    if (!a || !f.aim || !('x' in ev)) return;
    const age = this.now - f.born;
    const fr = atlas.frame(a, Math.min(a.frames.length - 1, Math.floor(age * a.fps)));
    // the way the gale goes, on screen (the ground is squashed by the tilt)
    const dir = Math.atan2(Math.sin(f.aim.angle) * K, Math.cos(f.aim.angle));
    const flip = Math.cos(dir) < 0;
    // the arc: wound back, then a fast sweep that overshoots a little and settles
    let off: number;
    if (age < 0.1) off = -1.1;
    else if (age < 0.34) {
      const p = (age - 0.1) / 0.24;
      off = -1.1 + 1.25 * (1 - (1 - p) * (1 - p) * (1 - p));
    } else off = 0.15 * Math.max(0, 1 - (age - 0.34) / 0.2);
    // in the art the leaf points FAN_LEAF radians from the handle; mirrored when the fan blows to the left
    const leaf = flip ? Math.PI - FAN_LEAF : FAN_LEAF;
    const rot = dir + (flip ? -off : off) - leaf;
    const alpha = Math.min(1, age / 0.08) * Math.min(1, (f.life - age) / 0.25);
    const k = (FAN_WIDTH * R) / a.w;
    const pivotX = a.w * FAN_PIVOT[0];
    const pivotY = a.h * FAN_PIVOT[1];
    const px = mapX(ev.x + Math.cos(f.aim.angle) * FAN_HAND[0]);
    const py = mapY(ev.y + Math.sin(f.aim.angle) * FAN_HAND[0], FAN_HAND[1]);
    const c = Math.cos(rot);
    const s = Math.sin(rot);
    const P = (bx: number, by: number): [number, number] => {
      let lx = (bx - pivotX) * k;
      const ly = (by - pivotY) * k;
      if (flip) lx = -lx;
      return [px + lx * c - ly * s, py + lx * s + ly * c];
    };
    const [x0, y0] = P(fr.ox, fr.oy);
    const [x1, y1] = P(fr.ox + fr.w, fr.oy);
    const [x2, y2] = P(fr.ox + fr.w, fr.oy + fr.h);
    const [x3, y3] = P(fr.ox, fr.oy + fr.h);
    b.spriteQuad(fr.sheet, x0, y0, x1, y1, x2, y2, x3, y3, fr.u0, fr.v0, fr.u1, fr.v1, alpha);
  }

  /** The fan's gale: a swarm of small whirlwinds springing up all over a fan that opens to the left of Tang
   *  Sanzang, each running outward along its ray so together they sweep away from him. */
  private gale(b: ShapeBatch, f: Fx): void {
    const age = this.now - f.born;
    const ev = f.ev;
    if (!('x' in ev) || !f.aim) return;
    const { angle, half } = f.aim;
    const cx = ev.x;
    const cy = ev.y;
    const hash = (i: number, k: number) => {
      const v = Math.sin(i * 127.1 + k * 311.7) * 43758.5453;
      return v - Math.floor(v);
    };
    // how far the map goes from Tang along a direction
    const reachAt = (a: number) => {
      const dx = Math.cos(a);
      const dy = Math.sin(a);
      let t = 1e9;
      if (dx < -1e-6) t = Math.min(t, -cx / dx);
      if (dx > 1e-6) t = Math.min(t, (FIELD.w - cx) / dx);
      if (dy < -1e-6) t = Math.min(t, -cy / dy);
      if (dy > 1e-6) t = Math.min(t, (FIELD.h - cy) / dy);
      return t;
    };
    // in step with the demons (game.ts, the fan's blow): the whirlwinds spring up all over the fan (anywhere from
    // near Tang to the far side of the map) and fade in while the demons stand, run outward along their rays while
    // the demons are carried back, with the same easing, and fade out once the demons have landed
    const smooth = (v: number) => v * v * (3 - 2 * v);
    const { blowDelay, blowSeconds } = SPELLS.fan;
    const move = Math.max(0, Math.min(1, (age - blowDelay) / blowSeconds));
    const ease = 1 - (1 - move) * (1 - move);
    const alpha = smooth(Math.min(1, age / blowDelay)) * smooth(Math.max(0, Math.min(1, (GALE_LIFE - age) / GALE_FADE_OUT)));
    if (alpha <= 0) return;
    const list: { x: number; y: number; s: number; alpha: number; spin: number; i: number }[] = [];
    for (let i = 0; i < GALE_TWISTERS; i++) {
      // spread evenly across the fan with a little jitter
      const u = (i + 0.2 + hash(i, 2) * 0.6) / GALE_TWISTERS;
      const a = angle - half + 2 * half * u;
      const far = Math.max(2, reachAt(a) - 1.2);
      const r0 = 1 + (far - 1) * 0.85 * hash(i, 3);
      const r = Math.min(far, r0 + TWISTER_RUN * (0.8 + 0.4 * hash(i, 7)) * ease);
      // sways sideways a little as it goes
      const side = Math.sin(age * (3 + hash(i, 4) * 2) + i) * 0.3;
      const x = cx + Math.cos(a) * r - Math.sin(a) * side;
      const y = cy + Math.sin(a) * r + Math.cos(a) * side;
      const size = (0.75 + 0.35 * hash(i, 5)) * (0.85 + 0.25 * ease);
      list.push({ x, y, s: size, alpha, spin: age * (1 + 0.2 * hash(i, 6)), i });
    }
    list.sort((p, q) => p.y - q.y);
    for (const t of list) this.twister(b, t.x, t.y, t.s, t.spin, t.alpha, t.i);
  }

  /** One small whirlwind standing on the ground at (x, y) metres, `s` its size (1 = about 2 m tall): the painted
   *  whirlwind (fx-twister-play) spinning on its loop, every other one mirrored so they don't turn in step. */
  private twister(b: ShapeBatch, x: number, y: number, s: number, spin: number, alpha: number, seed: number): void {
    const a = atlas.anim('fx-twister-play');
    if (!a) return;
    const fi = Math.floor(spin * TWISTER_FPS + seed * 3) % a.frames.length;
    this.drawFx(b, a, fi, x, y, TWISTER_WIDTH * s, 0, alpha, seed % 2 === 1, 'base');
  }



  /** A frame of an effect drawn as lying flat on the ground (its image is a circle seen at the map's tilt), centred
   *  at (cx, cy) map px, `width` px across, turned by `angle` radians about its centre on the ground. */
  private groundSprite(b: ShapeBatch, a: Anim, frame: number, cx: number, cy: number, width: number, angle: number, alpha: number): void {
    const f = atlas.frame(a, frame);
    const tilt = a.h / a.w; // how much the ground circle is squashed on screen
    const c = Math.cos(angle);
    const s = Math.sin(angle);
    // box px -> ground coordinates (the box is a square on the ground, `width` a side), turned, then squashed
    const P = (bx: number, by: number): [number, number] => {
      const gx = (bx / a.w - 0.5) * width;
      const gy = (by / a.h - 0.5) * width;
      return [cx + gx * c - gy * s, cy + (gx * s + gy * c) * tilt];
    };
    const [x0, y0] = P(f.ox, f.oy);
    const [x1, y1] = P(f.ox + f.w, f.oy);
    const [x2, y2] = P(f.ox + f.w, f.oy + f.h);
    const [x3, y3] = P(f.ox, f.oy + f.h);
    b.spriteQuad(f.sheet, x0, y0, x1, y1, x2, y2, x3, y3, f.u0, f.v0, f.u1, f.v1, alpha);
  }

  /** The effects with their own drawing code (see Fx.kind). */
  private special(b: ShapeBatch, f: Fx, a: Anim): void {
    const age = this.now - f.born;
    const ev = f.ev;
    const at = f.at ?? ('x2' in ev ? { x: ev.x2, y: ev.y2 } : 'x' in ev ? { x: ev.x, y: ev.y } : { x: 0, y: 0 });
    const out = Math.min(1, (f.life - age) / 0.3); // fade over the last 0.3 s
    switch (f.kind) {
      case 'jet': {
        // the jet image (thin tail on the left, foaming head on the right) laid from the mouth to the target's body,
        // shooting out over its first 0.07 s
        const from = f.from!;
        const tx = mapX(at.x);
        const ty = mapY(at.y, f.lift ?? 0.4);
        const reach = Math.min(1, age / 0.07);
        const dx = (tx - from.x) * reach;
        const dy = (ty - from.y) * reach;
        const len = Math.hypot(dx, dy);
        if (len < 4) return;
        const thick = Math.min(0.55 * PPU, len * 0.4);
        const ux = dx / len;
        const uy = dy / len;
        const nx = -uy * thick;
        const ny = ux * thick;
        const fr = atlas.frame(a, Math.floor(age * a.fps) % a.frames.length);
        const s0 = fr.ox / a.w;
        const s1 = (fr.ox + fr.w) / a.w;
        const t0 = fr.oy / a.h - 0.5;
        const t1 = (fr.oy + fr.h) / a.h - 0.5;
        const P = (s: number, t: number): [number, number] => [from.x + dx * s + nx * t, from.y + dy * s + ny * t];
        const [x0, y0] = P(s0, t0);
        const [x1, y1] = P(s1, t0);
        const [x2, y2] = P(s1, t1);
        const [x3, y3] = P(s0, t1);
        b.spriteQuad(fr.sheet, x0, y0, x1, y1, x2, y2, x3, y3, fr.u0, fr.v0, fr.u1, fr.v1, Math.min(1, out * 1.5));
        return;
      }
      case 'vase': {
        // drawn so its stream (frames 4-5) falls onto the target and its mouth hangs about 2.1 m above it. Frames:
        // 0 appear, 1-2 light gathers at the mouth, 3 tilt, 4-5 pour (the dew lands at `delay`), 6 trickle.
        const s = SPELLS.ganlu;
        const times = [0, 0.1, 0.25, 0.45, 0.55, 0.75, s.delay + 0.35];
        let fi = 0;
        while (fi < times.length - 1 && age >= times[fi + 1]!) fi++;
        const W = 2.0;
        const k = (W * PPU) / a.w;
        this.drawFx(b, a, fi, at.x - 0.05, at.y, W, 0, Math.min(1, age / 0.1, out), false, 'feet');
        // the gathering light at the mouth: grows and throbs until the vase tips
        if (age < 0.6) {
          const mx = mapX(at.x - 0.05) - (a.w * k) / 2 + a.w * k * 0.36;
          const my = mapY(at.y) - a.h * k + a.h * k * 0.25;
          const grow = Math.min(1, age / 0.45) * (age > 0.45 ? 1 - (age - 0.45) / 0.15 : 1);
          const r = (0.25 + 0.55 * grow) * PPU * (1 + 0.08 * Math.sin(age * 40));
          b.ellipse(mx, my, r, r, 0xffe9a0, grow, GLOW);
          b.ellipse(mx, my, r * 0.45, r * 0.45, 0xffffff, grow, GLOW);
        }
        // where the dew lands, a golden ring runs out over the circle
        const p = (age - s.delay) / 0.45;
        if (p >= 0 && p < 1 && 'r' in ev) {
          const r = ev.r * (0.25 + 0.75 * p);
          b.ellipse(mapX(at.x), mapY(at.y), r * R, r * R * K, 0xffe08a, (1 - p) * 0.9, RING);
          b.ellipse(mapX(at.x), mapY(at.y), r * R, r * R * K, 0xfff1b8, (1 - p) * 0.35, GLOW);
        }
        return;
      }
      case 'lotus': {
        // draws itself in (frames 0-2), then lies faintly on the ground turning slowly (frame 3) until the demons
        // move again; over its last 0.5 s it swells by a tenth and fades out
        const fi = age < 0.3 ? Math.floor(age / 0.1) : 3;
        const end = Math.max(0, 1 - (f.life - age) / 0.5); // 0 until the last 0.5 s, then up to 1
        const ease = end * (2 - end);
        const W = (f.width ?? 4) * (1 + 0.1 * ease) * R;
        const turn = Math.max(0, age - 0.3) * 0.2; // radians a second
        this.groundSprite(b, a, fi, mapX(at.x), mapY(at.y), W, turn, 0.4 * (1 - ease));
        return;
      }
      case 'chant': {
        // the lotus ring blooms round Tang Sanzang, and three golden bands of light, one after another, sweep out
        // from him over the whole map (past its farthest corner), keeping their width as they go, and fade
        const cx = mapX(at.x);
        const cy = mapY(at.y);
        const bloom = age / 0.9;
        if (bloom < 1) this.drawFx(b, a, Math.min(a.frames.length - 2, 1 + Math.floor(bloom * 5)), at.x, at.y, 2 + 4 * bloom, 0, 0.9 * (1 - bloom * bloom), false, 'ground');
        let reach = 0;
        for (const [x, y] of [[0, 0], [FIELD.w, 0], [0, FIELD.h], [FIELD.w, FIELD.h]] as const) reach = Math.max(reach, Math.hypot(x - at.x, y - at.y));
        reach += 1;
        for (let i = 0; i < 3; i++) {
          const t = (age - i * 0.3) / 1.6;
          if (t < 0 || t >= 1) continue;
          const r = (0.8 + (reach - 0.8) * (1 - (1 - t) * (1 - t))) * R; // eases out
          const fade = 1 - t * t;
          const n = Math.max(24, Math.min(160, Math.round((2 * Math.PI * r) / (0.35 * R))));
          let px = cx + r;
          let py = cy;
          for (let k = 1; k <= n; k++) {
            const th = (k / n) * Math.PI * 2;
            const x = cx + Math.cos(th) * r;
            const y = cy + Math.sin(th) * r * K;
            b.ellipse(x, y, 0.7 * R, 0.7 * R * K, 0xffd76a, 0.5 * fade, GLOW);
            b.line(px, py, x, y, 12, 0xfff3c4, 0.9 * fade);
            px = x;
            py = y;
          }
        }
        return;
      }
    }
  }

  /**
   * The frame of a fighter's swing on the road (Bajie, his soldiers, the monkey clones), one swing per blow like the
   * towers': the weapon comes down on the attack's hit frame just as the blow lands (and its sound plays), winds up
   * while the next blow is due and holds the ready pose (the first frame) in between. `due` is when the next blow may
   * land (the sim's cooldown, set to the last blow + `interval`).
   */
  private blowFrame(atk: Anim, time: number, due: number, interval: number): number {
    const n = atk.frames.length;
    const hit = atk.hit ?? Math.floor(n / 2);
    const fps = Math.max(atk.fps, n / interval);
    const since = time - (due - interval);
    const toNext = due - time;
    if (since >= 0 && since < (n - hit) / fps) return hit + Math.floor(since * fps);
    if (toNext > -0.05 && toNext < hit / fps) return Math.min(hit - 1, Math.max(0, Math.floor(hit - toNext * fps)));
    return 0;
  }

  /** Tower as a sprite (idle, or the attack played once from its last strike). False if there is no art for it yet. */
  private towerSprite(b: ShapeBatch, g: Game, t: Tower): boolean {
    const key = `${t.kind}-${t.tier + 1}`;
    // Bajie fights down on the road; his platform keeps his banner, grander each tier, waving (each out of step)
    if (t.kind === 'bajie') {
      const post = atlas.anim(`${key}-post`);
      if (!post) return false;
      const { x, y } = standAt(t, false);
      const frame = Math.floor(this.now * post.fps + t.id * 5) % post.frames.length;
      this.towerMarks(b, g, t, x, y, this.drawAnim(b, post, frame, x, y, false), post.w);
      return true;
    }
    const idle = atlas.anim(`${key}-idle`);
    if (!idle) return false;
    const attack = atlas.anim(`${key}-attack`);
    const since = g.time - t.firedAt;
    const back = t.aimY < t.y - 0.5 ? atlas.anim(`${key}-attack-back`) : undefined;
    const flip = t.aimX < t.x - 0.1;
    let top: number;
    const atk = back ?? attack;
    // The blow lands on the attack's hit frame exactly when the tower fires: wind up while the next shot is due,
    // follow through after it. Played fast enough that a whole swing fits between two shots. A fast tower that
    // keeps fighting holds the swing's ready pose (its first and last frame) between shots instead of dropping
    // back to idle for a frame, which would make it twitch.
    let fi = -1;
    if (atk) {
      const n = atk.frames.length;
      const hit = atk.hit ?? Math.floor(n / 2);
      const interval = towerInterval(t.kind, t.tier);
      const fps = Math.max(atk.fps, n / interval);
      const toNext = t.cd - g.time;
      if (since < (n - hit) / fps) fi = hit + Math.floor(since * fps);
      else if (since < 3 && toNext > -0.05 && toNext < hit / fps) fi = Math.min(hit - 1, Math.max(0, Math.floor(hit - toNext * fps)));
      else if (interval - n / fps < 0.25 && since < interval * 1.5 && toNext > -0.05) fi = 0;
    }
    // the tier pips and the stun ring stay where it stands idle, whichever way an attack moves the drawing
    const { x, y } = standAt(t, flip);
    if (atk && fi >= 0) {
      const at = standAt(t, flip, back ? 'attack-back' : 'attack');
      top = this.drawAnim(b, atk, fi, at.x, at.y, flip);
    } else top = this.drawAnim(b, idle, Math.floor(this.now * idle.fps + t.id) % idle.frames.length, x, y, flip);
    this.towerMarks(b, g, t, x, y, top, idle.w);
    return true;
  }

  /** Over a tower drawn standing at (x, y) map px, its top at `top` and `w` atlas px wide: its tier pips, and the web or
   *  the stun ring while it is put out of action. */
  private towerMarks(b: ShapeBatch, g: Game, t: Tower, x: number, y: number, top: number, w: number): void {
    for (let i = 0; i <= t.tier; i++) b.ellipse(x - t.tier * 9 + i * 18, top - 10, 6, 6, 0xffe08a);
    const web = t.webbed ? atlas.anim('fx-web-play') : undefined;
    if (web) this.drawFx(b, web, Math.min(web.frames.length - 1, 5), t.x, t.y, 1.5, 0.75);
    else if (g.time < t.disabledUntil) b.ellipse(x, (y + top) / 2, w / atlas.scale / 2, w / atlas.scale / 2, t.webbed ? 0xffffff : 0xffd24a, 0.75, RING);
  }

  private tower(b: ShapeBatch, kind: TowerKind, x: number, y: number, tier: number, out: boolean, disabled: boolean, webbed: boolean, selected: boolean): void {
    const h = 0.75 + tier * 0.12;
    const r = (0.42 + tier * 0.06) * R;
    const cx = mapX(x);
    const cy = mapY(y, h);
    if (!out) b.ellipse(cx, mapY(y), 0.7 * R, 0.3 * R, 0x000000, 0.3);
    if (out) {
      // only the banner stays on the platform while Bajie is down on the road
      b.rect(cx - 3, cy - r, 6, r * 2 + h * PPU * 0.4, 0x3a2a20);
      b.rect(cx + 3, cy - r, r * 0.9, r * 0.8, 0xb8322a);
    } else {
      b.ellipse(cx, cy, r + 4, r + 4, selected ? 0xffe08a : 0x14161c);
      b.ellipse(cx, cy, r, r, TOWER_COLOR[kind]);
      if (kind === 'dragon') b.ellipse(cx, cy, r * 0.75, r * 0.75, 0x5ec8e6, 1, RING);
    }
    for (let i = 0; i <= tier; i++) b.ellipse(cx - (tier * 9) + i * 18, cy - r - 12, 6, 6, 0xffe08a);
    if (disabled) b.ellipse(cx, cy, r + 6, r + 6, webbed ? 0xffffff : 0xffd24a, webbed ? 0.85 : 0.7, RING);
    if (webbed) for (let i = 0; i < 3; i++) b.line(cx - r, cy - r + i * r, cx + r, cy + r - i * r, 2, 0xffffff, 0.7);
  }

  private bar(b: ShapeBatch, cx: number, y: number, w: number, frac: number, col = 0xd64535): void {
    b.rect(cx - w / 2 - 2, y - 2, w + 4, 9, 0x111111, 0.85);
    b.rect(cx - w / 2, y, w * Math.max(0, frac), 5, col);
  }

  private effects(b: ShapeBatch, g: Game, ground: boolean): void {
    for (const f of this.fx) {
      const anim = f.anim ? atlas.anim(f.anim) : undefined;
      if ((anim !== undefined && f.anchor === 'ground') !== ground) continue;
      const k = (this.now - f.born) / f.life;
      const a = 1 - k;
      const ev = f.ev;
      if (f.follow !== undefined) {
        const e = g.enemies.find((x) => x.id === f.follow && x.alive);
        if (e) f.at = { x: e.x, y: e.y };
      }
      if (f.kind === 'gale') {
        if (f.anim === 'fanswing') this.fanSwing(b, f);
        else this.gale(b, f);
        continue;
      }
      if (f.kind && anim) {
        this.special(b, f, anim);
        continue;
      }
      if (anim) {
        const age = this.now - f.born;
        const fi = f.hold ? holdFrame(age, f.life, anim.fps, anim.frames.length, f.hold) : Math.floor(age * anim.fps);
        const at = f.at ?? ('x2' in ev ? { x: ev.x2, y: ev.y2 } : 'x' in ev ? { x: ev.x, y: ev.y } : undefined);
        if (!at) continue;
        if (f.width) this.drawFx(b, anim, fi, at.x, at.y, f.width, f.lift ?? 0, (f.hold ? 1 : Math.min(1, a * 3)) * (f.alpha ?? 1), f.flip, f.anchor);
        else this.drawAnim(b, anim, fi, mapX(at.x), mapY(at.y), ev.e === 'die' && ev.id % 2 === 1);
        continue;
      }
      switch (ev.e) {
        case 'strike':
          b.line(mapX(ev.x1), mapY(ev.y1, 0.8), mapX(ev.x2), mapY(ev.y2, 0.3), ev.kind === 'dragon' ? 8 : 6, ev.kind === 'dragon' ? 0x7fe0ff : 0xffd24a, a);
          break;
        case 'boom':
          b.ellipse(mapX(ev.x), mapY(ev.y), ev.r * R * (0.4 + k * 0.6), ev.r * R * K * (0.4 + k * 0.6), 0xd8c08a, a * 0.8, RING);
          b.ellipse(mapX(ev.x), mapY(ev.y), ev.r * R * 0.6, ev.r * R * K * 0.6, 0xd8c08a, a * 0.3);
          break;
        case 'die': {
          const die = atlas.anim(`${ev.kind}-die`);
          if (die) {
            this.drawAnim(b, die, Math.floor((this.now - f.born) * die.fps), mapX(ev.x), mapY(ev.y), false);
            b.ellipse(mapX(ev.x) + k * 30, mapY(ev.y, 0.8 + k * 1.2), 9, 9, 0xffd24a, a);
            break;
          }
          b.ellipse(mapX(ev.x), mapY(ev.y, 0.4 + k * 0.6), 0.35 * R * (1 + k), 0.35 * R * (1 + k), 0xcfd6dc, a * 0.6);
          b.ellipse(mapX(ev.x) + k * 30, mapY(ev.y, 0.8 + k * 1.2), 9, 9, 0xffd24a, a);
          break;
        }
        case 'cast':
        case 'ability': {
          const col = ev.e === 'cast' ? ({ ganlu: 0x9fe6c8, clones: 0xffd24a, freeze: 0xffe08a, fan: 0xffffff, chant: 0xffd24a } as const)[ev.spell] : ev.kind === 'goldLight' ? 0xffd24a : 0xffffff;
          const r = ev.r || 6;
          b.ellipse(mapX(ev.x), mapY(ev.y), r * R * (0.5 + k * 0.5), r * R * K * (0.5 + k * 0.5), col, a * 0.9, RING);
          b.ellipse(mapX(ev.x), mapY(ev.y), r * R, r * R * K, col, a * 0.18);
          break;
        }
        case 'vent':
          b.ellipse(mapX(ev.x), mapY(ev.y, k * 1.2), 0.7 * R * (1 - k * 0.5), 0.9 * R * (1 - k * 0.3), 0xff7a1a, a * 0.85);
          break;
        case 'pot':
          b.line(mapX(ev.x1), mapY(ev.y1, 0.5), mapX(ev.x2), mapY(ev.y2, 0.3), 5, 0xff7a1a, a);
          break;
        case 'web':
          b.ellipse(mapX(ev.x), mapY(ev.y, 0.8), 0.9 * R * (1 - k * 0.3), 0.9 * R * (1 - k * 0.3), 0xffffff, a * 0.7, RING);
          break;
        case 'shift':
          b.ellipse(mapX(ev.x), mapY(ev.y, 0.6), 1.4 * R * (0.5 + k), 1.4 * R * (0.5 + k), 0xe6ecf2, a * 0.6);
          break;
        case 'reveal':
          b.ellipse(mapX(ev.x), mapY(ev.y, 0.4), 0.9 * R * (0.4 + k), 0.9 * R * (0.4 + k), 0xff8a3a, a, RING);
          break;
        case 'miss':
          b.ellipse(mapX(ev.x), mapY(ev.y, 0.6 + k), 10, 10, 0xffffff, a * 0.6, RING);
          break;
        default:
          break;
      }
    }
  }
}
