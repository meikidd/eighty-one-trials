import { ENEMIES } from '../data/enemies';
import { FIELD } from '../data/levels';
import type { Play } from '../game/play';
import type { SpellId } from '../sim/types';
import { audio } from './audio';

/** How each kind of demon dies (the rest dissolve into smoke). */
const DEATH: Record<string, string> = {
  skeleton: 'die-bone', bonecrow: 'die-bone',
  lavaImp: 'die-ember', firecrow: 'die-ember',
  spiderling: 'die-bug', beetle: 'die-bug', bug: 'die-bug',
};
/** Bosses that are beaten without dying: the White Bone Lady's disguises flee or drop away (a shift sounds instead). */
const NOT_DEAD = new Set(['baigu1', 'baigu2', 'baigu3']);
/** Bosses heavy enough to be heard walking, and how often a foot comes down (game seconds). */
const HEAVY = new Set(['bull', 'whiteBull', 'centipede']);
const STEP_EVERY = 0.95;
const SHIFT: Record<string, string> = { whiteBull: 'bull-shift', baiguTrue: 'baigu-shift', summon: 'summon', flee: 'baigu-flee' };
/** A creature's call as it comes on, at most once in this many game seconds per call. */
const CALLS: Record<string, string> = { wolf: 'wolf-howl', bonecrow: 'crow-caw', firecrow: 'crow-caw' };
const CALL_EVERY = 15;
const SPELLS: SpellId[] = ['ganlu', 'clones', 'freeze', 'fan', 'chant'];
/** The towers' and fighters' blows come thick and fast (Wukong alone swings twice a second): kept quiet, and thinned
 *  harder than other sounds, so a full field of towers is a busy patter, not a din (the user's playtest, 2026-12-08). */
const BLOW = { voices: 2, gap: 0.09 } as const;

/** Left-right placement of something at x metres, kept narrow so nothing sits hard in one ear. */
const pan = (x: number) => (x / FIELD.w - 0.5) * 1.2;

/**
 * Sound cues for one level: what the game did this frame (Play.frameEvents) turned into sounds, plus what sounds
 * without an event: heavy bosses' footsteps, a spell coming off cooldown, a wolf howling or a crow calling as it comes
 * on, and the scrolls of the tower card and the in-game menu opening and closing. Updated every frame, paused or not.
 */
export class Cues {
  private readonly play: Play;
  private readonly seen = new Set<number>();
  private readonly lastStep = new Map<number, { at: number; d: number }>();
  private readonly lastCall = new Map<string, number>();
  private readonly ready = new Map<SpellId, boolean>();
  private menuOpen = false;
  private card = 'none';

  constructor(play: Play) {
    this.play = play;
    for (const s of SPELLS) this.ready.set(s, play.game.spellAvailable(s));
  }

  update(): void {
    const p = this.play;
    const g = p.game;
    for (const ev of p.frameEvents) {
      switch (ev.e) {
        case 'strike':
          if (ev.kind === 'wukong') {
            // his own swing never sounded like one; Sha Wujing's staff whooshing out does, so it serves both for now
            // (counted apart, so Wukong's many swings never crowd out Sha Wujing's own). The hit after it is a staff
            // landing on a body, chosen after the first round's metallic hit was taken off (2026-12-08)
            audio.play('shaseng-throw', { ...BLOW, voice: 'wukong-swing', vol: 0.22, pan: pan(ev.x1) });
            audio.play('wukong-hit', { ...BLOW, vol: 0.3, delay: 0.05, pan: pan(ev.x2) });
          } else if (ev.kind === 'dragon') {
            audio.play('dragon-jet', { ...BLOW, vol: 0.3, pan: pan(ev.x1) });
            audio.play('water-hit', { ...BLOW, vol: 0.3, delay: 0.18, pan: pan(ev.x2) });
          }
          break;
        case 'throw':
          audio.play('shaseng-throw', { ...BLOW, vol: 0.35, pan: pan(ev.x) });
          break;
        case 'boom':
          audio.play('shaseng-boom', { ...BLOW, vol: 0.5, pan: pan(ev.x) });
          if (ev.sand) audio.play('shaseng-sand', { ...BLOW, vol: 0.25, delay: 0.1, pan: pan(ev.x) });
          break;
        case 'melee':
          // Bajie strikes slowly and hard: he stays a little above the other towers' patter. The monkey clones strike
          // without a sound: the user kept them quiet when Wukong got his new hit (2026-12-08)
          if (ev.who === 'hero') audio.play('bajie-rake', { ...BLOW, vol: 0.6, pan: pan(ev.x) });
          else if (ev.who === 'soldier') audio.play('soldier-clash', { ...BLOW, vol: 0.2, pan: pan(ev.x) });
          break;
        case 'miss':
          audio.play('miss', { vol: 0.55, pan: pan(ev.x) });
          break;
        case 'die':
          if (ENEMIES[ev.kind]?.role === 'boss') {
            if (!NOT_DEAD.has(ev.kind)) {
              audio.play('boss-die', { pitch: 0 });
              audio.duck(2.5);
            }
          } else audio.play(DEATH[ev.kind] ?? 'die-smoke', { vol: 0.55, pan: pan(ev.x) });
          if (ev.gold > 0) audio.play('coin', { vol: 0.4, delay: 0.12, pan: pan(ev.x) });
          break;
        case 'fall':
          audio.play(ev.hero ? 'bajie-fall' : 'soldier-fall', { vol: ev.hero ? 0.85 : 0.45, pan: pan(ev.x) });
          break;
        case 'leak':
          audio.play('leak', { pitch: 0 });
          break;
        case 'build':
          audio.play(ev.upgrade ? 'upgrade' : 'build', { pitch: 0, pan: pan(ev.x) });
          if (ev.kind === 'dragon') audio.play('dragon-roar', { vol: 0.55, delay: 0.35, pan: pan(ev.x) });
          break;
        case 'sell':
          audio.play('sell', { pitch: 0, pan: pan(ev.x) });
          break;
        case 'wave':
          if (ev.early) audio.play('call-early', { pitch: 0 });
          if (ev.boss) {
            audio.play('boss-enter', { pitch: 0, delay: ev.early ? 0.3 : 0 });
            audio.duck(3.5);
          } else audio.play('wave-gong', { pitch: 0, vol: 0.75, delay: ev.early ? 0.3 : 0 });
          break;
        case 'cast':
          audio.play(ev.spell, { pitch: 0 });
          if (ev.spell === 'fan') audio.play('vent-out', { vol: 0.6, delay: 0.35 });
          break;
        case 'ability':
          audio.play(ev.kind === 'fan' ? 'ironfan-gust' : 'goldlight', { pan: pan(ev.x) });
          break;
        case 'shift': {
          const id = SHIFT[ev.kind];
          if (id) audio.play(id, { pitch: 0, pan: pan(ev.x) });
          break;
        }
        case 'vent':
          audio.play('vent', { vol: 0.3, pan: pan(ev.x) });
          break;
        case 'pot':
          audio.play('pot-throw', { vol: 0.55, pan: pan(ev.x1) });
          audio.play('pot-smash', { vol: 0.7, delay: 0.4, pan: pan(ev.x2) });
          break;
        case 'web':
          audio.play('web', { pan: pan(ev.x) });
          break;
        case 'reveal':
          audio.play('reveal', { pan: pan(ev.x) });
          break;
        case 'charge':
          audio.play('bull-charge', { pan: pan(ev.x) });
          break;
        case 'end':
          audio.play(ev.won ? 'win' : 'lose', { pitch: 0 });
          audio.duck(5, 0.25);
          break;
        default:
          break;
      }
    }

    for (const e of g.enemies) {
      if (!e.alive) continue;
      if (!this.seen.has(e.id)) {
        this.seen.add(e.id);
        const call = CALLS[e.def.id];
        if (call && g.time - (this.lastCall.get(call) ?? -CALL_EVERY) >= CALL_EVERY) {
          this.lastCall.set(call, g.time);
          audio.play(call, { vol: 0.4, pan: pan(e.x) });
        }
      }
      if (HEAVY.has(e.def.id)) {
        const s = this.lastStep.get(e.id);
        if (!s) this.lastStep.set(e.id, { at: g.time, d: e.d });
        else if (g.time - s.at >= STEP_EVERY) {
          if (e.d > s.d + 0.05) audio.play('boss-step', { vol: 0.5, pan: pan(e.x) }); // only while it walks
          this.lastStep.set(e.id, { at: g.time, d: e.d });
        }
      }
    }

    for (const s of SPELLS) {
      const r = g.spellAvailable(s);
      if (r && this.ready.get(s) === false) audio.play('spell-ready', { vol: 0.45, pitch: 0 });
      this.ready.set(s, r);
    }

    if (p.menuOpen !== this.menuOpen) {
      this.menuOpen = p.menuOpen;
      audio.play(p.menuOpen ? 'ui-open' : 'ui-close', { pitch: 0, vol: 0.7 });
    }
    const card = p.sel.kind === 'pad' ? `pad${p.sel.pad}` : p.sel.kind === 'tower' ? `tower${p.sel.tower}` : 'none';
    if (card !== this.card) {
      // a card shut by building, upgrading or selling makes no rustle: the build, upgrade or sale sounds instead
      if (card !== 'none') audio.play('ui-open', { pitch: 0, vol: 0.55 });
      else if (!p.closedByChoice) audio.play('ui-close', { pitch: 0, vol: 0.5 });
      this.card = card;
    }
  }
}
