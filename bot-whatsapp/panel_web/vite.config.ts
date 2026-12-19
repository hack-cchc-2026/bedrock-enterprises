import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  base: '/panel/',
  plugins: [react(), tailwindcss()],
  server: {
    proxy: { '/panel/api': 'http://localhost:8000', '/panel/entrar': 'http://localhost:8000' },
  },
})
