import { defineConfig } from 'vite'

// Relative base: works under https://<user>.github.io/<repo>/ whatever the repo is called.
export default defineConfig({ base: './', build: { chunkSizeWarningLimit: 900 } })
