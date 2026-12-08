import { defineConfig } from 'vite';

// Relative base so the built site works from any static host or sub-path.
export default defineConfig({
  base: './',
  build: { target: 'es2022', assetsInlineLimit: 0 },
  server: { host: true },
});
