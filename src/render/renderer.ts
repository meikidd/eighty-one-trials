import * as THREE from 'three';
import { ShapeBatch } from './batch';
import { MapLayer } from './map';

/** Owns the WebGL2 context and the camera transform (map pixels -> screen). */
export class Renderer {
  readonly gl: THREE.WebGLRenderer;
  readonly batch = new ShapeBatch();
  /** The painted map, drawn under the batch. */
  readonly map = new MapLayer(this.batch);
  private readonly scene = new THREE.Scene();
  private readonly camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  /** CSS pixels. */
  width = 1;
  height = 1;
  dpr = 1;

  constructor(canvas: HTMLCanvasElement) {
    this.gl = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false, depth: false, stencil: false, powerPreference: 'high-performance' });
    this.gl.setClearColor(0x0e1116);
    this.scene.add(this.map.mesh, this.batch.mesh);
    this.resize();
  }

  resize(): void {
    this.dpr = Math.min(window.devicePixelRatio || 1, 2);
    this.width = window.innerWidth;
    this.height = window.innerHeight;
    this.gl.setPixelRatio(this.dpr);
    this.gl.setSize(this.width, this.height, false);
    this.batch.uniforms.uRes.value.set(this.width * this.dpr, this.height * this.dpr);
  }

  /** Centre of the view in map pixels, and CSS pixels per map pixel. */
  setView(cx: number, cy: number, scale: number): void {
    this.batch.uniforms.uCenter.value.set(cx, cy);
    this.batch.uniforms.uScale.value = scale * this.dpr;
  }

  render(): void {
    this.gl.render(this.scene, this.camera);
  }
}
