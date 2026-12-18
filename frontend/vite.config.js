import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

const isAndroid = process.platform === 'android'

export default defineConfig({
  plugins: [react()],

  css: {
    transformer: 'postcss',
  },

  build: {
    cssMinify: isAndroid ? false : 'lightningcss',
  },
})
