import { FIELD } from '../data/levels.ts';

/** Ground projection: x metres -> PPU px; depth metres -> PPU*K px (about a 49-degree camera); height metres -> PPU px up. */
export const PPU = 128;
export const K = 0.75;
export const MAP_W = FIELD.w * PPU;
export const MAP_H = FIELD.h * PPU * K;

export const mapX = (x: number): number => x * PPU;
export const mapY = (y: number, h = 0): number => y * PPU * K - h * PPU;
