import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig(({command}) => ({
  plugins: [{
    name: 'erp-api-origin',
    enforce: 'pre',
    transform(code, id) {
      if (command === 'build' && id.replaceAll(String.fromCharCode(92), '/').includes('/src/')) {
        return code.replaceAll('http://127.0.0.1:8000', '').replaceAll('http://localhost:8000', '')
      }
    },
  }, react()],
}))
