import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), {
    name: 'cloud-api-origin',
    enforce: 'pre',
    transform(code, id) {
      if (process.env.ERP_CLOUD_BUILD === '1' && /[\\/]src[\\/].*\\.[jt]sx?$/.test(id)) {
        return code.replaceAll('http://127.0.0.1:8000', '').replaceAll('http://localhost:8000', '')
      }
    },
  }],
})
