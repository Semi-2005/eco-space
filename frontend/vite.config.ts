import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // Telefon sayfayı Cloudflare Tunnel üzerinden açar.
    allowedHosts: ['.trycloudflare.com'],
    // Tarayıcı yalnızca bu adrese bağlanır: tek tünel yeter, CORS ve HTTPS karışımı sorunu çıkmaz.
    proxy: {
      '/api': 'http://127.0.0.1:8000',
      '/frame': 'http://127.0.0.1:8001',
    },
  },
})
