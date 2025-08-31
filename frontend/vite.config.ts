import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': {
        target: 'http://localhost:8086',
        changeOrigin: true,
      }
      ,
      '/send-news': {
        target: 'http://localhost:8086',
        changeOrigin: true,
      }
    }
  }
})
