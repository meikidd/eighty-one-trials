import type { Vec } from './types.ts';

export interface PathPoint {
  x: number;
  y: number;
  /** Unit direction of travel at this point. */
  dx: number;
  dy: number;
}

/** A polyline the demons walk along, parameterised by distance travelled. */
export class Path {
  readonly pts: readonly Vec[];
  readonly cum: readonly number[];
  readonly length: number;

  constructor(pts: readonly Vec[]) {
    if (pts.length < 2) throw new Error('Path needs at least two points');
    this.pts = pts;
    const cum = [0];
    for (let i = 1; i < pts.length; i++) {
      const a = pts[i - 1]!;
      const b = pts[i]!;
      cum.push(cum[i - 1]! + Math.hypot(b.x - a.x, b.y - a.y));
    }
    this.cum = cum;
    this.length = cum[cum.length - 1]!;
  }

  at(d: number): PathPoint {
    const n = this.pts.length;
    if (d <= 0) return this.seg(0, 0);
    if (d >= this.length) return this.seg(n - 2, 1);
    let lo = 0;
    let hi = n - 1;
    while (hi - lo > 1) {
      const mid = (lo + hi) >> 1;
      if (this.cum[mid]! <= d) lo = mid;
      else hi = mid;
    }
    const len = this.cum[lo + 1]! - this.cum[lo]!;
    return this.seg(lo, len > 0 ? (d - this.cum[lo]!) / len : 0);
  }

  private seg(i: number, t: number): PathPoint {
    const a = this.pts[i]!;
    const b = this.pts[i + 1]!;
    const len = Math.hypot(b.x - a.x, b.y - a.y) || 1;
    return { x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t, dx: (b.x - a.x) / len, dy: (b.y - a.y) / len };
  }

  /** Closest point on the path to p: its distance along the path and its distance from p. */
  nearest(p: Vec): { d: number; dist: number; x: number; y: number } {
    let best = { d: 0, dist: Infinity, x: 0, y: 0 };
    for (let i = 0; i < this.pts.length - 1; i++) {
      const a = this.pts[i]!;
      const b = this.pts[i + 1]!;
      const vx = b.x - a.x;
      const vy = b.y - a.y;
      const l2 = vx * vx + vy * vy || 1;
      const t = Math.max(0, Math.min(1, ((p.x - a.x) * vx + (p.y - a.y) * vy) / l2));
      const x = a.x + vx * t;
      const y = a.y + vy * t;
      const dd = Math.hypot(p.x - x, p.y - y);
      if (dd < best.dist) best = { d: this.cum[i]! + t * Math.sqrt(l2), dist: dd, x, y };
    }
    return best;
  }
}
