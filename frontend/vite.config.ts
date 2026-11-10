import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      // Dev workflow: `vite dev` on :5173 talks to the FastAPI server on :8000.
      '/api': 'http://127.0.0.1:8000',
    },
  },
})
