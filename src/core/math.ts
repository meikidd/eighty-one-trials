export const clamp = (v: number, lo: number, hi: number): number => (v < lo ? lo : v > hi ? hi : v);
export const lerp = (a: number, b: number, t: number): number => a + (b - a) * t;
/** Frame-rate independent exponential approach: move `a` toward `b` with a half-life in seconds. */
export const damp = (a: number, b: number, halfLife: number, dt: number): number =>
  lerp(a, b, 1 - Math.pow(2, -dt / Math.max(1e-6, halfLife)));
