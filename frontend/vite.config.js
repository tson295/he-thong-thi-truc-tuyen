import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Dev: proxy tới backend local (uvicorn :8000). Production: Nginx phục vụ SPA và proxy /api, /ws.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': 'http://localhost:8000',
      '/ws': { target: 'ws://localhost:8000', ws: true },
    },
  },
})
