import { clamp } from '../core/math';
import { MAP_H, MAP_W } from '../render/view';

/** Fits the map to the screen, with zoom (wheel / pinch) and pan when zoomed in. Units: map pixels and CSS pixels. */
export class Camera {
  cx = MAP_W / 2;
  cy = MAP_H / 2;
  zoom = 1;
  private vw = 1;
  private vh = 1;
  /** Screen margins kept clear for the HUD bars (CSS px); the HUD measures its bars and sets them (setHud). */
  private top = 56;
  private bottom = 110;

  resize(vw: number, vh: number): void {
    this.vw = vw;
    this.vh = vh;
    this.clampView();
  }

  /** The HUD bars' extent: `top` px down from the top edge, `bottom` px up from the bottom edge. */
  setHud(top: number, bottom: number): void {
    if (top === this.top && bottom === this.bottom) return;
    this.top = top;
    this.bottom = bottom;
    this.clampView();
  }

  fit(): number {
    return Math.min(this.vw / MAP_W, (this.vh - this.top - this.bottom) / MAP_H);
  }

  get scale(): number {
    return this.fit() * this.zoom;
  }

  /** Screen centre offset so the fitted map sits between the HUD bars. */
  private get shiftY(): number {
    return (this.top - this.bottom) / 2;
  }

  toMap(sx: number, sy: number): { x: number; y: number } {
    return { x: (sx - this.vw / 2) / this.scale + this.cx, y: (sy - this.vh / 2 - this.shiftY) / this.scale + this.cy };
  }

  toScreen(mx: number, my: number): { x: number; y: number } {
    return { x: (mx - this.cx) * this.scale + this.vw / 2, y: (my - this.cy) * this.scale + this.vh / 2 + this.shiftY };
  }

  /** The view centre to pass to the renderer (accounts for the HUD shift). */
  renderCenter(): { x: number; y: number } {
    return { x: this.cx, y: this.cy - this.shiftY / this.scale };
  }

  zoomAt(sx: number, sy: number, factor: number): void {
    const before = this.toMap(sx, sy);
    this.zoom = clamp(this.zoom * factor, 1, 3);
    const after = this.toMap(sx, sy);
    this.cx += before.x - after.x;
    this.cy += before.y - after.y;
    this.clampView();
  }

  pan(dxScreen: number, dyScreen: number): void {
    this.cx -= dxScreen / this.scale;
    this.cy -= dyScreen / this.scale;
    this.clampView();
  }

  private clampView(): void {
    const hw = this.vw / 2 / this.scale;
    const hh = (this.vh - this.top - this.bottom) / 2 / this.scale;
    this.cx = hw * 2 >= MAP_W ? MAP_W / 2 : clamp(this.cx, hw, MAP_W - hw);
    this.cy = hh * 2 >= MAP_H ? MAP_H / 2 : clamp(this.cy, hh, MAP_H - hh);
  }
}
