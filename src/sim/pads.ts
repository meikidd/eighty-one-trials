import { FIELD } from '../data/levels.ts';
import type { Path } from './path.ts';
import type { Vec } from './types.ts';

export function roadSamples(paths: readonly Path[]): Vec[] {
  const out: Vec[] = [];
  for (const path of paths) {
    for (let d = 0; d <= path.length; d += 0.5) {
      const q = path.at(d);
      if (q.x < 0 || q.y < 0 || q.x > FIELD.w || q.y > FIELD.h) continue;
      if (out.some((o) => Math.hypot(o.x - q.x, o.y - q.y) < 0.3)) continue;
      out.push({ x: q.x, y: q.y });
    }
  }
  return out;
}

export function roadDistance(p: Vec, paths: readonly Path[]): number {
  let m = Infinity;
  for (const path of paths) m = Math.min(m, path.nearest(p).dist);
  return m;
}
