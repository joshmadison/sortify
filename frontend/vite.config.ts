import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      // changeOrigin: false keeps the browser's Host header (localhost:5173),
      // which matches its Origin, so the backend's cross-site check passes.
      '/api': { target: 'http://127.0.0.1:8000', changeOrigin: false },
    },
  },
})
