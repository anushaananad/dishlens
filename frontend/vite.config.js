import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  // Replace 'dishlens' with your actual GitHub repo name.
  // This makes assets load correctly on https://username.github.io/dishlens/
  base: '/dishlens/',

  plugins: [react()],

  // Static export for GitHub Pages
  build: {
    outDir: 'dist',
  },

  server: {
    port: 3000,
    // Local dev: proxy to your local backend (uvicorn running on 8000)
    proxy: {
      '/identify': 'http://localhost:8000',
      '/recipes':  'http://localhost:8000',
      '/health':   'http://localhost:8000',
    }
  }
})
