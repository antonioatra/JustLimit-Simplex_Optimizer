import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { fileURLToPath } from 'node:url'

const esToolkitCompatAlias = (name: string) => ({
  find: `es-toolkit/compat/${name}`,
  replacement: fileURLToPath(
    new URL(`./src/vendor/es-toolkit-compat/${name}.ts`, import.meta.url),
  ),
})

// https://vite.dev/config/
export default defineConfig({
  resolve: {
    alias: [
      esToolkitCompatAlias('get'),
      esToolkitCompatAlias('isPlainObject'),
      esToolkitCompatAlias('last'),
      esToolkitCompatAlias('maxBy'),
      esToolkitCompatAlias('minBy'),
      esToolkitCompatAlias('omit'),
      esToolkitCompatAlias('range'),
      esToolkitCompatAlias('sortBy'),
      esToolkitCompatAlias('sumBy'),
      esToolkitCompatAlias('throttle'),
      esToolkitCompatAlias('uniqBy'),
    ],
  },
  plugins: [react(), tailwindcss()],
})
