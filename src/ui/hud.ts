import { audio } from '../audio/audio';
import { t, type StringKey } from '../i18n';
import { BAJIE, DRAGON, SELL_REFUND, SHASENG, TOWER_KINDS, WUKONG, towerCost, towerRange } from '../data/towers';
import { SPELLS, SPELL_AIM } from '../data/spells';
import { WAVES } from '../data/waves';
import type { Play } from '../game/play';
import { atlas } from '../render/atlas';
import type { SpellId, TowerKind } from '../sim/types';

/**
 * DOM HUD over the canvas: resources, the call-wave buttons at the entrances, spells, the build / tower menus, boss bar, hints, the
 * greybox tower labels, the in-game menu and the result. Rebuilt per level; `update` runs every frame and only touches what changed.
 */
const el = <K extends keyof HTMLElementTagNameMap>(tag: K, cls = '', text = ''): HTMLElementTagNameMap[K] => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text) e.textContent = text;
  return e;
};

/** The HUD's size follows the window's (1 at 1280 x 720) between these. */
const UI_MIN = 0.85;
const UI_MAX = 1.5;

/** The size of the HUD and the level select against their 1280 x 720 design (CSS `--ui`): the window's, within reason. */
export function uiScale(): number {
  return Math.min(UI_MAX, Math.max(UI_MIN, Math.min(window.innerWidth / 1280, window.innerHeight / 720)));
}

/** The sound button's speaker, drawn in ink: sound waves while on, a cinnabar cross while muted (CSS shows one). */
const SPEAKER =
  '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true">' +
  '<path d="M3.5 9.2h3.6l5.2-4.4c.5-.4 1.2 0 1.2.6v13.2c0 .6-.7 1-1.2.6l-5.2-4.4H3.5c-.6 0-1-.4-1-1V10.2c0-.6.4-1 1-1z" fill="currentColor"/>' +
  '<g class="w" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><path d="M16.3 9.2c1.4 1.6 1.4 4 0 5.6"/><path d="M18.9 6.6c2.8 3 2.8 7.8 0 10.8"/></g>' +
  '<g class="x" fill="none" stroke="#b3302a" stroke-width="2.2" stroke-linecap="round"><path d="M16.2 9.4l5 5.2M21.2 9.4l-5 5.2"/></g>' +
  '</svg>';

/** One of the round icons cut by tools/cut_icons.py, as a CSS background. */
const icon = (name: string) => `url(${import.meta.env.BASE_URL}assets/icons/${name}.webp)`;
const SHORT: Record<TowerKind, string> = { wukong: '悟', bajie: '八', shaseng: '沙', dragon: '龙' };
/** How far past its range the range ring's picture reaches (its petals stand out of the band), as a share of the range. */
const RING_REACH = 1.12;
/** How far either side of an empty pad's centre its card keeps clear when it goes beside the pad (metres). */
const PAD_REACH = 1.3;
/** A call button's radius at HUD scale 1 at its widest, with the countdown ring (CSS px: .call-spot is 60 px square,
 *  its base and ring --ring outside that). */
const CALL_R = 44;
/** The boss bar's trail of health just lost: it holds this long after the last hit (ms), then runs down to the health
 *  left at this share of the bar a second; it never trails by more than TRAIL_MAX, so steady damage still shows. */
const TRAIL_HOLD = 400;
const TRAIL_SPEED = 0.35;
const TRAIL_MAX = 0.15;

export interface HudActions {
  onMenu(): void;
  onRetry(): void;
  /** Starts the next level; left out on the last level, where the result has no 下一难. */
  onNext?(): void;
}

export class Hud {
  readonly root = el('div', 'hud');
  private readonly zen = el('span', 'stat zen');
  private readonly gold = el('span', 'stat gold');
  private readonly wave = el('span', 'stat wave');
  private readonly pauseBtn = el('button', 'btn small');
  private readonly speedBtn = el('button', 'btn small');
  /** One call-wave button per route, at its entrance (LevelDef.calls); those of the routes the next wave takes show. */
  private readonly calls: { b: HTMLButtonElement; label: HTMLElement; name: HTMLElement; bonus: HTMLElement; left: HTMLElement; route: number }[] = [];
  private readonly spells = el('div', 'spells');
  private readonly spellBtns = new Map<SpellId, { b: HTMLButtonElement; cd: HTMLElement }>();
  private readonly popup = el('div', 'popup');
  private readonly hint = el('div', 'hint');
  private readonly boss = el('div', 'boss');
  private readonly bossName = el('span', 'boss-name');
  private readonly bossFace = el('i', 'boss-face');
  private bossId = '';
  private readonly bossFill = el('div', 'boss-fill');
  private readonly bossTrail = el('div', 'boss-trail');
  /** The boss's health at the last frame, where its trail is, when it was last hurt and when the bar was last drawn. */
  private bossHp = 1;
  private trailHp = 1;
  private bossHitAt = 0;
  private bossDrawnAt = 0;
  private readonly labels = el('div', 'labels');
  private readonly labelPool = new Map<number, HTMLElement>();
  private readonly result = el('div', 'result');
  /** The in-game menu over the paused game (the same scroll as the result). */
  private readonly menu = el('div', 'result');
  /** Sound, left of 暂停 on the top bar: a speaker button that mutes and unmutes (it follows the M key too, waves or a
   *  cross saying which) and a volume slider beside it, on one scroll. */
  private readonly sound = el('div', 'sound');
  private readonly muteBtn = el('button', 'mute');
  private readonly volume = el('input', 'vol');
  private readonly banner = el('div', 'banner');
  private popupKey = '';
  /** The HUD's size against its 1280 x 720 design (CSS `--ui`), and the top bar's bottom edge (screen px). */
  private uiScale = 0;
  private barTop = 56;
  /** The spell bar's top edge (screen px), measured each frame. */
  private spellsTop = 0;
  private shown = new Map<HTMLElement, string>();
  private bannerUntil = 0;
  private tipped = false;
  private tipUntil = 0;
  /** An instant spell just cast: say what it did for a moment. */
  private castHint: SpellId | null = null;
  private castHintUntil = 0;

  private readonly play: Play;
  private readonly actions: HudActions;
  /** What the map must stay clear of: the top bar's two halves and the spell buttons. */
  private readonly topParts: HTMLElement[] = [];

  constructor(play: Play, actions: HudActions) {
    this.play = play;
    this.actions = actions;
    const top = el('div', 'topbar');
    const left = el('div', 'stats');
    left.append(this.zen, this.gold, this.wave);
    const right = el('div', 'controls');
    const menuBtn = el('button', 'btn small', t('menu'));
    menuBtn.onclick = () => play.openMenu();
    this.pauseBtn.onclick = () => (play.paused = !play.paused);
    this.speedBtn.onclick = () => (play.speed = play.speed === 1 ? 2 : 1);
    this.muteBtn.title = t('soundTitle');
    this.muteBtn.innerHTML = SPEAKER;
    this.muteBtn.onclick = () => audio.setMuted(!audio.muted);
    const v = this.volume;
    Object.assign(v, { type: 'range', min: '0', max: '1', step: '0.01', title: t('volume') });
    v.value = String(audio.volume);
    v.style.setProperty('--v', v.value);
    v.oninput = () => {
      audio.setVolume(Number(v.value));
      if (audio.muted && Number(v.value) > 0) audio.setMuted(false); // turning it up means wanting to hear it
      v.style.setProperty('--v', v.value);
    };
    v.onchange = () => v.blur(); // let go of the keys: the arrows and space belong to the game
    this.sound.append(this.muteBtn, v);
    right.append(this.sound, this.pauseBtn, this.speedBtn, menuBtn);
    top.append(left, right);
    this.topParts.push(left, right);

    const bottom = el('div', 'bottombar');
    const spellIds: SpellId[] = ['ganlu', 'clones', play.game.level.power];
    const keys = ['Q', 'W', 'E'];
    spellIds.forEach((id, i) => {
      const b = el('button', 'btn spell');
      const ic = el('span', 'icon');
      ic.style.backgroundImage = icon(`spell-${id}`);
      const cd = el('div', 'cd');
      ic.append(cd);
      const name = el('span', 'name', t(`spell.${id}` as StringKey));
      name.append(el('span', 'key', ` (${keys[i]})`));
      b.append(ic, name);
      b.title = t(`spell.hint.${id}` as StringKey);
      b.onclick = () => play.cast(id);
      this.spellBtns.set(id, { b, cd });
      this.spells.append(b);
    });
    bottom.append(this.spells);
    const callLayer = el('div', 'calls');
    play.game.level.calls.forEach((_, route) => {
      const b = el('button', 'call-spot');
      const label = el('span', 'call-label');
      const name = el('b');
      const bonus = el('span', 'bonus');
      const left = el('span', 'left');
      label.append(name, bonus, left);
      b.append(el('i', 'call-base'), el('i', 'call-ring'), el('i', 'call-lit'), el('i', 'call-icon'), label);
      b.title = t('callTitle');
      b.onclick = () => play.callWave();
      this.calls.push({ b, label, name, bonus, left, route });
      callLayer.append(b);
    });

    const bossInfo = el('div', 'boss-info');
    const track = el('div', 'boss-track');
    track.append(this.bossTrail, this.bossFill);
    bossInfo.append(this.bossName, track);
    this.boss.append(this.bossFace, bossInfo);
    const rotate = el('div', 'rotate-hint', t('rotateHint'));
    const menuBox = el('div', 'result-box');
    const menuRow = el('div', 'row');
    const resume = el('button', 'btn primary', t('continueGame'));
    resume.onclick = () => play.closeMenu();
    const restart = el('button', 'btn', t('restart'));
    restart.onclick = () => actions.onRetry();
    const leave = el('button', 'btn', t('back'));
    leave.onclick = () => actions.onMenu();
    menuRow.append(restart, leave, resume); // the main button last, as on the result
    menuBox.append(el('h2', 'pause', t('menuTitle')), menuRow);
    this.menu.append(menuBox);
    this.menu.onclick = (e) => {
      if (e.target === this.menu) play.closeMenu(); // a click beside the scroll closes it too
    };
    this.toggle(this.menu, false);
    this.root.append(this.labels, callLayer, top, rotate, this.boss, this.banner, bottom, this.popup, this.hint, this.menu, this.result);
    this.popup.addEventListener('pointerdown', (e) => e.stopPropagation());
  }

  private set(e: HTMLElement, text: string): void {
    if (this.shown.get(e) !== text) {
      e.textContent = text;
      this.shown.set(e, text);
    }
  }

  private toggle(e: HTMLElement, on: boolean): void {
    e.style.display = on ? '' : 'none';
  }

  update(now: number): void {
    const p = this.play;
    const g = p.game;
    // the HUD grows and shrinks with the window (1 at 1280 x 720), within reason; the camera's zoom never scales it
    const k = uiScale();
    if (k !== this.uiScale) {
      this.uiScale = k;
      this.root.style.setProperty('--ui', String(k));
    }
    // fit the map between the bars as they really are (they wrap on narrow screens)
    const topEdge = Math.max(...this.topParts.map((e) => e.getBoundingClientRect().bottom));
    const spells = this.spells.getBoundingClientRect();
    this.spellsTop = spells.top;
    this.barTop = Math.ceil(topEdge) + 4;
    if (spells.height > 0) p.camera.setHud(this.barTop, Math.ceil(window.innerHeight - spells.top) + 4);
    this.set(this.zen, `${t('zen')} ${Math.max(0, g.zen)}/${g.zenMax}`);
    this.set(this.gold, `${t('gold')} ${g.gold}`);
    this.set(this.wave, t('waveOf', { n: g.wave, total: g.waves.length }));
    this.set(this.pauseBtn, p.paused ? t('resume') : t('pause'));
    if (this.sound.classList.contains('muted') !== audio.muted || !this.muteBtn.ariaLabel) {
      this.sound.classList.toggle('muted', audio.muted);
      this.muteBtn.ariaLabel = audio.muted ? t('muted') : t('sound');
    }
    this.set(this.speedBtn, `${t('speed')} ×${p.speed}`);
    this.zen.classList.toggle('low', g.zen / g.zenMax < 0.3);

    this.updateCalls();

    for (const [id, { b, cd }] of this.spellBtns) {
      const left = Math.max(0, g.ready[id] - g.time);
      const frac = left / SPELLS[id].cd;
      cd.style.transform = `scaleY(${frac})`;
      b.classList.toggle('armed', p.aim === id);
      b.disabled = left > 0 || g.result !== 'playing';
    }

    // boss
    const boss = g.enemies.find((e) => e.def.role === 'boss');
    this.toggle(this.boss, !!boss);
    if (boss) {
      // just under the top bar as it really is: on a narrow screen it wraps onto a second row (the bar is zoomed with the HUD)
      const top = `${Math.round((this.barTop - 3) / this.uiScale)}px`;
      if (this.boss.style.top !== top) this.boss.style.top = top;
    }
    if (boss) {
      this.set(this.bossName, t(`enemy.${boss.def.id}` as StringKey));
      const hp = Math.max(0, boss.hp / boss.maxHp);
      const now = performance.now();
      if (boss.def.id !== this.bossId) {
        this.bossId = boss.def.id;
        this.bossFace.style.backgroundImage = icon(`boss-${boss.def.id}`);
        this.bossHp = this.trailHp = hp;
      }
      if (hp < this.bossHp) this.bossHitAt = now;
      this.bossHp = hp;
      if (hp > this.trailHp) this.trailHp = hp;
      else if (now - this.bossHitAt > TRAIL_HOLD || this.trailHp - hp > TRAIL_MAX)
        this.trailHp = Math.max(hp, this.trailHp - (TRAIL_SPEED * Math.min(100, now - this.bossDrawnAt)) / 1000);
      this.bossDrawnAt = now;
      this.bossFill.style.setProperty('--hp', `${hp}`);
      this.bossTrail.style.setProperty('--hp', `${this.trailHp}`);
    }
    for (const ev of p.frameEvents) {
      if (ev.e === 'cast' && SPELL_AIM[ev.spell] === 0) {
        this.castHint = ev.spell;
        this.castHintUntil = now + 3;
      }
      if (ev.e === 'wave') {
        const special = ev.boss ? t(`enemy.${ev.boss}` as StringKey) : '';
        this.set(this.banner, `${t('waveOf', { n: ev.n, total: g.waves.length })}${special ? ` · ${special}` : ''}`);
        this.bannerUntil = now + 2.2;
      }
    }
    this.banner.classList.toggle('show', now < this.bannerUntil);
    // one-time tips the first time a mechanic shows up
    if (!this.tipped && g.enemies.some((e) => !e.revealed)) {
      this.tipped = true;
      this.tipUntil = now + 8;
    }

    // hints
    let hint = '';
    if (p.bot) hint = t('botPlaying', { s: p.bot.strategy });
    else if (p.aim) hint = `${t(`spell.hint.${p.aim}` as StringKey)} · ${t('aimCancel')}`;
    else if (p.rally) hint = `${t('rallyHint')} · ${t('aimCancel')}`;
    else if (p.paused) hint = t('paused');
    else if (this.castHint && now < this.castHintUntil) hint = `${t(`spell.${this.castHint}` as StringKey)}：${t(`spell.hint.${this.castHint}` as StringKey)}`;
    else if (now < this.tipUntil) hint = t('tipDisguise');
    this.set(this.hint, hint);
    this.toggle(this.hint, !!hint);
    if (hint) {
      // just above the spell bar (the hint is zoomed with the HUD)
      const bottom = `${Math.round((window.innerHeight - this.spellsTop + 10) / this.uiScale)}px`;
      if (this.hint.style.bottom !== bottom) this.hint.style.bottom = bottom;
    }

    this.updatePopup();
    this.updateLabels();
    this.toggle(this.menu, p.menuOpen);
    this.updateResult();
  }

  /**
   * The call buttons: at the entrances of the routes the next wave comes in by, while it can be called. Before the
   * first wave they glow and send out ripples; between waves a ring runs down the time left before the wave comes on
   * its own, and the label says the gold for calling it now and the seconds left. They keep the HUD's size whatever
   * the zoom, and stay on screen, label and all.
   */
  private updateCalls(): void {
    const p = this.play;
    const g = p.game;
    const next = g.canCall() && !p.bot ? g.waves[g.wave] : undefined;
    const routes = new Set(next?.spawns.map((s) => s.path % g.level.paths.length));
    const k = this.uiScale;
    const r = CALL_R * k;
    const first = g.wave === 0;
    const left = g.nextWaveAt === null ? 0 : Math.max(0, g.nextWaveAt - g.time);
    for (const c of this.calls) {
      const on = routes.has(c.route);
      this.toggle(c.b, on);
      if (!on) continue;
      c.b.classList.toggle('first', first);
      this.set(c.name, first ? t('callFirst') : t('callNext'));
      this.set(c.bonus, first ? '' : t('callBonus', { bonus: g.earlyBonus() }));
      this.set(c.left, first ? '' : t('callLeft', { s: Math.ceil(left) }));
      c.b.style.setProperty('--left', first ? '1' : (left / WAVES.gap).toFixed(3));
      const at = g.level.calls[c.route]!;
      const s = p.toScreen(at.x, at.y);
      const x = Math.max(r + 4, Math.min(window.innerWidth - r - 4, s.x));
      const y = Math.max(this.barTop + r, Math.min(this.spellsTop - r - 24 * k, s.y));
      c.b.style.transform = `translate(${x}px, ${y}px) scale(${k})`;
      // the label is wider than the button: slide it back on screen near the edges (in the button's own px)
      const half = (c.label.offsetWidth * k) / 2;
      const shift = Math.max(0, 6 + half - x) - Math.max(0, x + half - window.innerWidth + 6);
      c.label.style.marginLeft = `${Math.round(shift / k)}px`;
    }
  }

  private updateLabels(): void {
    const p = this.play;
    const seen = new Set<number>();
    for (const tw of p.game.towers) {
      seen.add(tw.id);
      let lab = this.labelPool.get(tw.id);
      if (!lab) {
        lab = el('div', 'tlabel', SHORT[tw.kind]);
        lab.style.color = tw.kind === 'dragon' ? '#2a5a7a' : '#1b1b1b';
        this.labels.append(lab);
        this.labelPool.set(tw.id, lab);
      }
      const s = p.toScreen(tw.x, tw.y, 0.75 + tw.tier * 0.12);
      const scale = Math.min(1.6, Math.max(0.6, p.camera.scale * 2.2));
      lab.style.transform = `translate(${s.x}px, ${s.y}px) translate(-50%, -50%) scale(${scale})`;
      const out = tw.kind === 'bajie' && p.game.soldiers.some((x) => x.tower === tw.id && x.hero && x.alive);
      lab.style.opacity = out || atlas.has(`${tw.kind}-${tw.tier + 1}-idle`) ? '0' : '1';
    }
    for (const [id, lab] of this.labelPool) {
      if (!seen.has(id)) {
        lab.remove();
        this.labelPool.delete(id);
      }
    }
  }

  private updatePopup(): void {
    const p = this.play;
    const g = p.game;
    const sel = p.sel;
    const tw = p.selectedTower();
    const key = sel.kind === 'pad' ? `pad${sel.pad}:${g.gold}` : tw ? `t${tw.id}:${tw.tier}:${g.gold}` : '';
    // the card goes away while the player places Bajie's rally point, so it never covers the ground to click
    if (!key || p.aim || p.bot || p.rally) {
      this.toggle(this.popup, false);
      this.popupKey = '';
      return;
    }
    if (key !== this.popupKey) {
      this.popupKey = key;
      this.popup.replaceChildren();
      if (sel.kind === 'pad') {
        TOWER_KINDS.forEach((kind, i) => {
          const cost = towerCost(kind, 0);
          const b = el('button', 'opt');
          b.disabled = g.gold < cost;
          const ic = el('i', 'icon');
          ic.style.backgroundImage = icon(`tower-${kind}`);
          b.append(ic, el('b', '', t(`tower.${kind}` as StringKey)), el('span', 'price', `${cost}`), el('span', 'key', String(i + 1)));
          b.title = t(`tower.${kind}.role` as StringKey);
          b.onclick = () => p.build(kind);
          this.popup.append(b);
        });
      } else if (tw) {
        const head = el('div', 'head');
        head.append(el('b', '', t(`tower.${tw.kind}` as StringKey)), el('span', '', ` ${t('tier', { n: tw.tier + 1 })}`));
        this.popup.append(head, el('div', 'stats-line', statsLine(tw.kind, tw.tier)));
        const next = towerCost(tw.kind, tw.tier + 1);
        const up = el('button', 'opt');
        if (Number.isFinite(next)) {
          up.append(el('b', '', t('upgrade')), el('span', 'price', `${next}`), el('span', 'key', 'U'));
          up.disabled = g.gold < next;
          up.onclick = () => p.upgrade();
          this.popup.append(el('div', 'stats-line next', '→ ' + statsLine(tw.kind, tw.tier + 1)));
        } else {
          up.append(el('b', '', t('maxTier')));
          up.disabled = true;
        }
        this.popup.append(up);
        if (tw.kind === 'bajie') {
          const r = el('button', 'opt');
          r.append(el('b', '', t('rally')), el('span', 'key', 'R'));
          r.onclick = () => p.startRally();
          this.popup.append(r);
        }
        const s = el('button', 'opt sell');
        s.append(el('b', '', t('sell')), el('span', 'price', `+${Math.floor(tw.spent * SELL_REFUND)}`), el('span', 'key', 'X'));
        s.onclick = () => p.sell();
        this.popup.append(s);
      }
    }
    this.toggle(this.popup, true);
    const anchor = sel.kind === 'pad' ? g.pads[sel.pad]! : tw!;
    const s = p.toScreen(anchor.x, anchor.y);
    const k = this.uiScale;
    const w = this.popup.offsetWidth * k;
    const h = this.popup.offsetHeight * k;
    const [x, y] = this.placeCard(s.x, s.y, w, h, tw ? towerRange(tw.kind, tw.tier) * RING_REACH : 0, anchor.x, anchor.y);
    this.popup.style.transform = `translate(${x}px, ${y}px) scale(${k})`;
  }

  /** Where the card (w x h px) goes for a pad or tower at screen (sx, sy): clear of its range ring (`reach` metres round
   *  ground point (gx, gy); 0 for a pad, which shows none, and keeps clear of the pad) if the screen has room above, below,
   *  right or left of it, in that order; else above it, overlapping. Always inside the screen between the top bar and the spell bar. */
  private placeCard(sx: number, sy: number, w: number, h: number, reach: number, gx: number, gy: number): [number, number] {
    const p = this.play;
    const k = this.uiScale;
    const gap = 8 * k;
    const lo = this.barTop;
    const hi = (this.spellsTop || window.innerHeight) - 8;
    const right = window.innerWidth - 8;
    const clampX = (x: number) => Math.max(8, Math.min(right - w, x));
    const clampY = (y: number) => Math.max(lo, Math.min(hi - h, y));
    // a pad: just above it (clear of the hero who will stand there), else below, else beside it
    const ring = reach > 0
      ? { top: p.toScreen(gx, gy - reach).y, bottom: p.toScreen(gx, gy + reach).y, left: p.toScreen(gx - reach, gy).x, right: p.toScreen(gx + reach, gy).x }
      : { top: sy - 48 * k, bottom: sy + 40 * k, left: p.toScreen(gx - PAD_REACH, gy).x, right: p.toScreen(gx + PAD_REACH, gy).x };
    if (ring.top - gap - h >= lo) return [clampX(sx - w / 2), ring.top - gap - h];
    if (ring.bottom + gap + h <= hi) return [clampX(sx - w / 2), ring.bottom + gap];
    if (ring.right + gap + w <= right) return [ring.right + gap, clampY(sy - h / 2)];
    if (ring.left - gap - w >= 8) return [ring.left - gap - w, clampY(sy - h / 2)];
    return [clampX(sx - w / 2), clampY(sy - h - 48 * k)];
  }

  private updateResult(): void {
    const g = this.play.game;
    if (g.result === 'playing') {
      this.toggle(this.result, false);
      return;
    }
    if (this.result.dataset.shown === g.result) return;
    this.result.dataset.shown = g.result;
    const won = g.result === 'won';
    const box = el('div', 'result-box');
    box.append(el('h2', won ? 'won' : 'lost', won ? t('won') : t('lost')), el('p', '', t('resultStats', { zen: Math.max(0, g.zen), max: g.zenMax, min: (g.time / 60).toFixed(1) })));
    const row = el('div', 'row');
    const retry = el('button', 'btn', t('retry'));
    retry.onclick = () => this.actions.onRetry();
    const back = el('button', 'btn', t('back'));
    back.onclick = () => this.actions.onMenu();
    row.append(retry, back);
    // the main button last: 下一难, or on the last level 返回选关 itself
    const onNext = this.actions.onNext;
    if (won && onNext) {
      const next = el('button', 'btn primary', t('next'));
      next.onclick = () => onNext();
      row.append(next);
    } else if (won) {
      back.classList.add('primary');
      row.append(back);
    }
    box.append(row);
    this.result.replaceChildren(box);
    this.toggle(this.result, true);
  }
}

function statsLine(kind: TowerKind, tier: number): string {
  switch (kind) {
    case 'wukong': {
      const s = WUKONG.tiers[tier];
      return s ? `伤害 ${s.dmg} · 间隔 ${s.interval}s · 射程 ${s.range}m${tier === 2 ? ' · 猴毛分身' : ''}` : '';
    }
    case 'bajie': {
      const s = BAJIE.tiers[tier];
      if (!s) return '';
      const hero = s.soldiers[0]!;
      return `八戒 血 ${hero.hp} · 伤害 ${hero.dmg[0]}–${hero.dmg[1]}${s.soldiers.length > 1 ? ` · 水兵 ×${s.soldiers.length - 1}` : ''}${tier === 2 ? ' · 横扫' : ''}`;
    }
    case 'shaseng': {
      const s = SHASENG.tiers[tier];
      return s ? `伤害 ${s.dmg} · 溅射 ${s.splash}m · 射程 ${s.range}m${s.sandSlow ? ` · 流沙 -${s.sandSlow * 100}%` : ''}` : '';
    }
    case 'dragon': {
      const s = DRAGON.tiers[tier];
      return s ? `伤害 ${s.dmg} · 弹跳 ${s.bounces} · 射程 ${s.range}m · 减速` : '';
    }
  }
}
