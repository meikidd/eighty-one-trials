import { PAD_RADIUS } from '../data/levels';
import { SPELL_AIM } from '../data/spells';
import { towerCost, towerRange } from '../data/towers';
import { Greybox, type Highlight } from '../render/greybox';
import type { Renderer } from '../render/renderer';
import { K, PPU } from '../render/view';
import { Bot, type Strategy } from '../sim/bot';
import { DT, Game, type GameEvent } from '../sim/game';
import type { Difficulty, LevelId, SpellId, TowerKind, Vec } from '../sim/types';
import { Camera } from './camera';

/**
 * One level being played: owns the Game, steps it at a fixed rate scaled by the speed setting, and turns player
 * intents (from the input layer and the HUD) into commands. Selection and aiming state live here.
 */
export type Selection = { kind: 'none' } | { kind: 'pad'; pad: number } | { kind: 'tower'; tower: number };

export class Play {
  readonly game: Game;
  readonly camera = new Camera();
  readonly bot: Bot | null;
  readonly level: LevelId;
  readonly difficulty: Difficulty;
  private readonly greybox = new Greybox();
  speed = 1;
  paused = false;
  sel: Selection = { kind: 'none' };
  aim: SpellId | null = null;
  rally = false;
  /** The card was last closed by a choice on it (building, upgrading, selling), not put away: the choice has its own
   *  sound, so the card's closing rustle is left out (src/audio/cues.ts). */
  closedByChoice = false;
  /** The in-game menu is open over the game, which is paused under it. */
  menuOpen = false;
  pointer: Vec | null = null;
  private acc = 0;
  private clock = 0;
  /** Events from the steps run this frame (for HUD and sound). */
  frameEvents: GameEvent[] = [];

  constructor(level: LevelId, difficulty: Difficulty, seed: number, bot: Strategy | null) {
    this.level = level;
    this.difficulty = difficulty;
    this.game = new Game(level, difficulty, seed);
    this.bot = bot ? new Bot(this.game, bot, seed) : null;
  }

  update(realDt: number): void {
    this.frameEvents = [];
    this.clock += realDt;
    if (this.paused || this.game.result !== 'playing') return;
    this.acc += Math.min(realDt, 0.1) * this.speed;
    let n = 0;
    while (this.acc >= DT && n++ < 12) {
      this.acc -= DT;
      if (this.bot) for (const c of this.bot.think()) this.game.command(c);
      this.game.step();
      this.greybox.push(this.game.events, this.clock, this.game);
      this.frameEvents.push(...this.game.events);
    }
    if (this.sel.kind === 'tower' && !this.game.towers.some((t) => this.sel.kind === 'tower' && t.id === this.sel.tower)) this.deselect();
  }

  draw(r: Renderer): void {
    const c = this.camera.renderCenter();
    r.setView(c.x, c.y, this.camera.scale);
    r.batch.begin();
    r.map.show(this.level);
    this.greybox.draw(r.batch, this.game, this.clock, this.acc / DT, this.highlight(), r.map.ready ? r.map : null);
    r.batch.end();
  }

  private highlight(): Highlight {
    const hl: Highlight = {};
    const g = this.game;
    if (this.sel.kind === 'pad') hl.pad = this.sel.pad;
    if (this.sel.kind === 'tower') {
      const t = this.selectedTower();
      if (t) {
        hl.tower = t.id;
        hl.range = towerRange(t.kind, t.tier);
      }
    }
    if (this.pointer && (this.aim || this.rally)) {
      const p = this.pointer;
      if (this.aim) hl.aim = { x: p.x, y: p.y, r: SPELL_AIM[this.aim], ok: this.aim !== 'clones' || g.onRoad(p), spell: this.aim };
      else {
        const t = this.selectedTower();
        hl.aim = { x: p.x, y: p.y, r: 0.4, ok: !!t && g.rallyValid(t, p) };
      }
    }
    return hl;
  }

  // ------------------------------------------------------------------------------------- coordinates

  /** Screen (CSS px) -> ground point in metres. */
  toWorld(sx: number, sy: number): Vec {
    const m = this.camera.toMap(sx, sy);
    return { x: m.x / PPU, y: m.y / (PPU * K) };
  }

  /** Ground point (metres, plus height) -> screen (CSS px). */
  toScreen(x: number, y: number, h = 0): Vec {
    return this.camera.toScreen(x * PPU, y * PPU * K - h * PPU);
  }

  // ------------------------------------------------------------------------------------- intents

  selectedTower() {
    const s = this.sel;
    return s.kind === 'tower' ? this.game.towers.find((t) => t.id === s.tower) : undefined;
  }

  deselect(): void {
    this.sel = { kind: 'none' };
    this.rally = false;
    this.closedByChoice = false;
  }

  /** Opens the in-game menu: the game pauses and whatever was selected or being aimed is dropped. */
  openMenu(): void {
    if (this.game.result !== 'playing') return;
    this.aim = null;
    this.deselect();
    this.menuOpen = true;
    this.paused = true;
  }

  /** Closes the in-game menu and carries on playing. */
  closeMenu(): void {
    if (!this.menuOpen) return;
    this.menuOpen = false;
    this.paused = false;
  }

  cancel(): void {
    if (this.aim || this.rally) {
      this.aim = null;
      this.rally = false;
    } else this.deselect();
  }

  /** A tap or click on the field. */
  click(sx: number, sy: number): void {
    const p = this.toWorld(sx, sy);
    const g = this.game;
    if (this.aim) {
      if (this.aim === 'clones' && !g.onRoad(p)) return;
      g.command({ t: 'cast', spell: this.aim, x: p.x, y: p.y });
      this.aim = null;
      return;
    }
    if (this.rally) {
      const t = this.selectedTower();
      // a valid spot sets it and closes the card; a miss just leaves rally mode, back to the card
      if (t && g.rallyValid(t, p)) {
        g.command({ t: 'rally', tower: t.id, x: p.x, y: p.y });
        this.deselect();
      } else this.rally = false;
      return;
    }
    const pad = this.padAt(sx, sy);
    if (pad === null) {
      this.deselect();
      return;
    }
    const tower = g.towerAt(pad);
    this.sel = tower ? { kind: 'tower', tower: tower.id } : { kind: 'pad', pad };
  }

  /** Pad under a screen point: on the pad's ellipse, or on the tower body standing on it. */
  padAt(sx: number, sy: number): number | null {
    const p = this.toWorld(sx, sy);
    let best: number | null = null;
    let bd = Infinity;
    this.game.pads.forEach((pad, i) => {
      const ground = Math.hypot(pad.x - p.x, pad.y - p.y);
      const body = this.toScreen(pad.x, pad.y, 0.85);
      const bodyPx = Math.hypot(body.x - sx, body.y - sy) / (this.camera.scale * PPU);
      const d = Math.min(ground / PAD_RADIUS, bodyPx / 0.6);
      if (d <= 1.15 && d < bd) {
        bd = d;
        best = i;
      }
    });
    return best;
  }

  build(kind: TowerKind): void {
    if (this.sel.kind !== 'pad') return;
    const pad = this.sel.pad;
    if (this.game.gold < towerCost(kind, 0)) return;
    this.game.command({ t: 'build', pad, kind });
    // select the new tower once it exists (after the next step)
    this.sel = { kind: 'none' };
    this.closedByChoice = true;
  }

  /** Every choice on the card closes it: building, upgrading, selling, and placing Bajie's rally point. */
  upgrade(): void {
    const t = this.selectedTower();
    if (!t) return;
    this.game.command({ t: 'upgrade', tower: t.id });
    this.deselect();
    this.closedByChoice = true;
  }

  sell(): void {
    const t = this.selectedTower();
    if (!t) return;
    this.game.command({ t: 'sell', tower: t.id });
    this.deselect();
    this.closedByChoice = true;
  }

  startRally(): void {
    const t = this.selectedTower();
    if (t && t.kind === 'bajie') {
      this.rally = true;
      this.aim = null;
    }
  }

  cast(spell: SpellId): void {
    if (!this.game.spellAvailable(spell)) return;
    if (SPELL_AIM[spell] === 0) {
      this.game.command({ t: 'cast', spell, x: 0, y: 0 });
      return;
    }
    this.aim = this.aim === spell ? null : spell;
    this.rally = false;
    this.deselect();
  }

  callWave(): void {
    this.game.command({ t: 'call' });
  }

  /** Keyboard pad navigation: move the selection to the nearest pad in a direction. */
  move(dx: number, dy: number): void {
    const g = this.game;
    const from = this.sel.kind === 'pad' ? g.pads[this.sel.pad] : this.selectedTower() ? g.pads[this.selectedTower()!.pad] : undefined;
    let best: number | null = null;
    let bd = Infinity;
    g.pads.forEach((p, i) => {
      if (!from) {
        const d = Math.hypot(p.x - 15, p.y - 10);
        if (d < bd) [bd, best] = [d, i];
        return;
      }
      const vx = p.x - from.x;
      const vy = p.y - from.y;
      const along = vx * dx + vy * dy;
      if (along <= 0.3) return;
      const across = Math.abs(vx * dy - vy * dx);
      const d = along + across * 2;
      if (d < bd) [bd, best] = [d, i];
    });
    if (best === null) return;
    const tower = g.towerAt(best);
    this.sel = tower ? { kind: 'tower', tower: tower.id } : { kind: 'pad', pad: best };
  }
}
