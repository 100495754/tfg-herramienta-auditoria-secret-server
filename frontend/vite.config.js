import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  // VITE_BASE_URL se inyecta en el build de GitHub Pages (/TFG-Auditoria/)
  // En dev local se deja vacío (raíz "/")
  base: process.env.VITE_BASE_URL ?? '/TFG-Auditoria/',
})
