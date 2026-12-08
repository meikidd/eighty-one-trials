import { describe, expect, it } from 'vitest';
import { Rng } from './rng.ts';

describe('Rng', () => {
  it('replays the same sequence from the same seed', () => {
    const a = new Rng(81);
    const b = new Rng(81);
    for (let i = 0; i < 100; i++) expect(a.next()).toBe(b.next());
  });

  it('stays inside the requested bounds', () => {
    const r = new Rng(7);
    for (let i = 0; i < 1000; i++) {
      const v = r.int(3, 5);
      expect(v).toBeGreaterThanOrEqual(3);
      expect(v).toBeLessThanOrEqual(5);
    }
  });
});
