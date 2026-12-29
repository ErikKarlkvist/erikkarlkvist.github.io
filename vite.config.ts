import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { fileURLToPath } from 'node:url'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  base: '/',
  build: {
    rollupOptions: {
      input: {
        main: fileURLToPath(new URL('./index.html', import.meta.url)),
        brollop: fileURLToPath(new URL('./brollop/index.html', import.meta.url)),
        otmSunApp: fileURLToPath(new URL('./otm-sun-app/index.html', import.meta.url)),
        otmSunAppDeck: fileURLToPath(new URL('./otm-sun-app/deck/index.html', import.meta.url)),
        garage: fileURLToPath(new URL('./garage/index.html', import.meta.url)),
      },
    },
  },
})
