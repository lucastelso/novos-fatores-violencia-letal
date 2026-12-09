import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),
  ],

  // Prefixo público do frontend. Precisa bater com o `location /app/` do nginx.conf
  // (o BrowserRouter usa import.meta.env.BASE_URL como basename).
  base: '/app/',

  // O ECharts (~710 kB, com os mapas) fica num chunk carregado só pelas abas com gráfico
  build: { chunkSizeWarningLimit: 750 },

  server: {
    port: 5173,
    strictPort: true,
    // Desenvolvimento (`npm run dev`): a API vem da stack local, pelo nginx (mesmo prefixo
    // /api, mesmo rate limit). O certificado local é autoassinado, daí `secure: false`.
    proxy: {
      '/api': { target: 'https://localhost:8444', secure: false, changeOrigin: true },
    },
  },
})
