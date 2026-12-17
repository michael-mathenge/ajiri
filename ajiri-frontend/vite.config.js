import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'
import tailwindcss from '@tailwindcss/vite'
import { readdirSync, readFileSync, statSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { constants, gzipSync } from 'node:zlib'

// WhiteNoise serves `file.gz` to browsers that accept gzip but never compresses
// on the fly, so the build writes those copies. index.html is left out: the
// build script rewrites it after Vite finishes.
// see ../ajiri-backend/docs/CONCEPTS.md#precompressed-assets
function precompress() {
  let outDir
  return {
    name: 'ajiri-precompress',
    apply: 'build',
    configResolved(config) {
      outDir = config.build.outDir
    },
    closeBundle() {
      for (const name of readdirSync(outDir, { recursive: true })) {
        const path = join(outDir, name)
        if (!/\.(js|css|svg)$/.test(name) || statSync(path).size < 1024)
          continue
        const source = readFileSync(path)
        const gzipped = gzipSync(source, {
          level: constants.Z_BEST_COMPRESSION,
        })
        // The header's OS byte differs between Windows and Linux; pin it so the
        // committed build matches CI's byte for byte.
        gzipped[9] = 255
        if (gzipped.length < source.length) writeFileSync(`${path}.gz`, gzipped)
      }
    },
  }
}

// https://vite.dev/config/
// see ../ajiri-backend/docs/CONCEPTS.md#development-tool-security
export default defineConfig({
  plugins: [react(), tailwindcss(), precompress()],
  test: {
    environment: 'jsdom',
    setupFiles: ['./src/test/setup.js'],
    clearMocks: true,
  },
})
