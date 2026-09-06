/**
 * Purpose: Vite build + dev-server configuration for the Bloom Watch RD dashboard.
 * Inputs:  Environment (none required); the backend is expected on :8000 in dev.
 * Outputs: - React plugin + Tailwind v4 plugin for the build pipeline.
 *          - "@" path alias -> ./src.
 *          - Dev proxy: "/api" -> http://localhost:8000 so the frontend calls the
 *            FastAPI backend with same-origin relative URLs, matching production
 *            where main.py serves both from one origin.
 */
import { fileURLToPath, URL } from 'node:url'

import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
})
