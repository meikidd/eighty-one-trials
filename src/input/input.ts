import type { Play } from '../game/play';
import { TOWER_KINDS } from '../data/towers';

/**
 * Mouse, touch and keyboard -> Play intents. A short press without movement is a click; a drag pans (when zoomed
 * in); two fingers pinch-zoom; the wheel zooms at the cursor. Gamepad support comes in P6.
 */
export class Input {
  private play: Play | null = null;
  private readonly pts = new Map<number, { x: number; y: number; sx: number; sy: number }>();
  private dragged = false;
  private pinch = 0;

  constructor(canvas: HTMLCanvasElement) {
    canvas.addEventListener('pointerdown', (e) => {
      canvas.setPointerCapture(e.pointerId);
      this.pts.set(e.pointerId, { x: e.clientX, y: e.clientY, sx: e.clientX, sy: e.clientY });
      if (this.pts.size === 1) this.dragged = false;
      if (this.pts.size === 2) this.pinch = this.spread();
    });
    canvas.addEventListener('pointermove', (e) => {
      const p = this.play;
      if (p) p.pointer = p.toWorld(e.clientX, e.clientY);
      const pt = this.pts.get(e.pointerId);
      if (!pt || !p) return;
      const dx = e.clientX - pt.x;
      const dy = e.clientY - pt.y;
      pt.x = e.clientX;
      pt.y = e.clientY;
      if (Math.hypot(pt.x - pt.sx, pt.y - pt.sy) > 8) this.dragged = true;
      if (this.pts.size === 2) {
        const s = this.spread();
        const c = this.centre();
        if (this.pinch > 0) p.camera.zoomAt(c.x, c.y, s / this.pinch);
        this.pinch = s;
        this.dragged = true;
      } else if (this.dragged) p.camera.pan(dx, dy);
    });
    const up = (e: PointerEvent) => {
      const pt = this.pts.get(e.pointerId);
      this.pts.delete(e.pointerId);
      if (!pt || !this.play) return;
      if (e.type === 'pointerup' && !this.dragged && this.pts.size === 0) {
        if (e.button === 2) this.play.cancel();
        else this.play.click(e.clientX, e.clientY);
      }
    };
    canvas.addEventListener('pointerup', up);
    canvas.addEventListener('pointercancel', up);
    canvas.addEventListener('contextmenu', (e) => e.preventDefault());
    canvas.addEventListener(
      'wheel',
      (e) => {
        e.preventDefault();
        this.play?.camera.zoomAt(e.clientX, e.clientY, Math.exp(-e.deltaY * 0.0015));
      },
      { passive: false },
    );
    window.addEventListener('keydown', (e) => this.key(e));
  }

  attach(play: Play | null): void {
    this.play = play;
    this.pts.clear();
  }

  private spread(): number {
    const [a, b] = [...this.pts.values()];
    return a && b ? Math.hypot(a.x - b.x, a.y - b.y) : 0;
  }

  private centre(): { x: number; y: number } {
    const [a, b] = [...this.pts.values()];
    return a && b ? { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 } : { x: 0, y: 0 };
  }

  private key(e: KeyboardEvent): void {
    const p = this.play;
    if (!p || e.repeat || e.metaKey || e.ctrlKey) return;
    const k = e.key.toLowerCase();
    // with the menu open only Esc does anything: it closes the menu
    if (p.menuOpen) {
      if (k === 'escape') {
        p.closeMenu();
        e.preventDefault();
      }
      return;
    }
    const n = Number(k);
    if (n >= 1 && n <= 4 && p.sel.kind === 'pad') p.build(TOWER_KINDS[n - 1]!);
    else if (k === 'u' || k === 'enter') p.upgrade();
    else if (k === 'x' || k === 'delete' || k === 'backspace') p.sell();
    else if (k === 'r') p.startRally();
    else if (k === ' ') p.callWave();
    else if (k === 'q') p.cast('ganlu');
    else if (k === 'w') p.cast('clones');
    else if (k === 'e') p.cast(p.game.level.power);
    else if (k === 'f') p.speed = p.speed === 1 ? 2 : 1;
    else if (k === 'p') p.paused = !p.paused;
    else if (k === 'escape') {
      if (p.aim || p.rally || p.sel.kind !== 'none') p.cancel();
      else p.paused = !p.paused;
    } else if (k === 'arrowleft') p.move(-1, 0);
    else if (k === 'arrowright') p.move(1, 0);
    else if (k === 'arrowup') p.move(0, -1);
    else if (k === 'arrowdown') p.move(0, 1);
    else return;
    e.preventDefault();
  }
}
