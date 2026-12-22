import { defineConfig, mergeConfig } from '../../frontend/node_modules/vite/dist/node/index.js'
import base from '../../frontend/vite.config.js'
import { fileURLToPath } from 'node:url'
const root = process.env.AGENT_ISOLATED_ROOT
if (!root) throw new Error('AGENT_ISOLATED_ROOT required')
const apiPort = Number(process.env.AGENT_DEMO_API_PORT || 8291)
export default mergeConfig(base, defineConfig({
  root: fileURLToPath(new URL('../../frontend', import.meta.url)),
  envDir: root,
  cacheDir: `${root}/vite-cache`,
  define: { 'import.meta.env.VITE_API_URL': JSON.stringify('/api') },
  plugins: [{ name: 'mock-demo-label', transformIndexHtml(html) {
    return html.replace('<body>', '<body><div role="note" style="position:relative;z-index:100;padding:8px;background:#fff4bd;color:#17232e;text-align:center">MOCK DEMO · Синтетические данные · НЕ Groq · 0 платных запросов</div>')
  } }],
  server: { host: '127.0.0.1', strictPort: true, proxy: {
    '/api': { target: `http://127.0.0.1:${apiPort}`, changeOrigin: true },
  } },
}))
