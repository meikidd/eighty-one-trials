import './ui/styles.css';
import { audio } from './audio/audio';
import { Cues } from './audio/cues';
import { t } from './i18n';
import { LEVEL_ORDER } from './data/levels';
import { Play } from './game/play';
import { Input } from './input/input';
import { atlas } from './render/atlas';
import { Renderer } from './render/renderer';
import type { Strategy } from './sim/bot';
import type { Difficulty, LevelId } from './sim/types';
import { Hud, uiScale } from './ui/hud';
import { levelSelect } from './ui/menu';

/**
 * App shell: level select -> play -> result. URL options: ?level=baigu&diff=hard to jump straight in,
 * ?bot=good|average|idle to watch the balance bot play, ?seed=N, ?slow=10 to run everything ten times slower (for
 * checking animations and effects frame by frame).
 */
function boot(): void {
  const canvas = document.getElementById('stage') as HTMLCanvasElement;
  const ui = document.getElementById('ui') as HTMLDivElement;
  document.title = t('title');
  if (!document.createElement('canvas').getContext('webgl2')) {
    ui.innerHTML = `<div class="fatal">${t('webglMissing')}</div>`;
    return;
  }

  const q = new URLSearchParams(location.search);
  const bot = (q.get('bot') as Strategy | null) ?? null;
  const seed = Number(q.get('seed') ?? 1);
  const slow = Math.max(1, Number(q.get('slow') ?? 1) || 1);
  let diff = (q.get('diff') as Difficulty | null) ?? 'normal';

  const renderer = new Renderer(canvas);
  const input = new Input(canvas);
  void atlas.load(renderer.batch);
  let play: Play | null = null;
  let hud: Hud | null = null;
  let cues: Cues | null = null;

  audio.init();
  if (import.meta.env.DEV) (window as unknown as { audio: typeof audio }).audio = audio;
  // every button clicks; a greyed-out one (too dear, still cooling down) answers with a dull knock instead
  ui.addEventListener(
    'pointerdown',
    (e) => {
      const b = e.target instanceof Element ? e.target.closest('button') : null;
      if (b) audio.play(b.disabled ? 'ui-deny' : 'ui-click', { vol: 0.6, pitch: 0.03 });
    },
    { capture: true },
  );
  // a mouse coming onto a button gets the click's tap, lighter and higher; once on the way in, not while it moves
  // within, and none for a greyed-out one. A touch has no hover. Listened to on the window so that passing over the
  // map in between counts as leaving.
  let over: Element | null = null;
  window.addEventListener('pointerover', (e) => {
    if (e.pointerType !== 'mouse') return;
    const b = e.target instanceof Element ? e.target.closest('button') : null;
    if (b === over) return;
    over = b;
    if (b && !b.disabled) audio.play('ui-click', { voice: 'ui-hover', vol: 0.24, rate: 1.2, pitch: 0.03 });
  });
  document.addEventListener('pointerout', (e) => {
    if (!e.relatedTarget) over = null; // left the window
  });

  const resize = () => {
    ui.style.setProperty('--ui', String(uiScale())); // the level select's size (the HUD sets its own every frame)
    renderer.resize();
    play?.camera.resize(renderer.width, renderer.height);
  };
  window.addEventListener('resize', resize);
  ui.style.setProperty('--ui', String(uiScale()));

  const menu = () => {
    play = null;
    hud = null;
    cues = null;
    audio.setScene('title');
    input.attach(null);
    ui.replaceChildren(
      levelSelect((level, d) => {
        diff = d;
        start(level);
      }, diff),
    );
  };

  const start = (level: LevelId) => {
    play = new Play(level, diff, seed, bot);
    if (import.meta.env.DEV) (window as unknown as { play: Play }).play = play; // for poking at it from the console
    play.camera.resize(renderer.width, renderer.height);
    input.attach(play);
    cues = new Cues(play);
    audio.setScene(level);
    const next = LEVEL_ORDER[LEVEL_ORDER.indexOf(level) + 1];
    hud = new Hud(play, {
      onMenu: menu,
      onRetry: () => start(level),
      onNext: next ? () => start(next) : undefined,
    });
    ui.replaceChildren(hud.root);
  };

  const lv = q.get('level') as LevelId | null;
  if (lv && LEVEL_ORDER.includes(lv)) start(lv);
  else menu();

  let last = performance.now();
  const frame = (ms: number) => {
    const dt = (ms - last) / 1000 / slow;
    last = ms;
    if (play && hud) {
      play.update(dt);
      cues?.update();
      play.draw(renderer);
      hud.update(ms / 1000);
    } else {
      renderer.batch.begin();
      renderer.batch.end();
    }
    renderer.render();
    requestAnimationFrame(frame);
  };
  requestAnimationFrame(frame);
}

boot();
