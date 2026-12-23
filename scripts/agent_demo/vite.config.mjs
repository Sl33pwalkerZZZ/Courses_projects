import { defineConfig, mergeConfig } from '../../frontend/node_modules/vite/dist/node/index.js'
import base from '../../frontend/vite.config.js'
import { fileURLToPath } from 'node:url'
const root = process.env.AGENT_ISOLATED_ROOT
if (!root) throw new Error('AGENT_ISOLATED_ROOT required')
const label = process.env.AGENT_DEMO_MODE === 'live'
  ? 'LIVE · Изолированная база · запросы к модели платные и ограничены бюджетом'
  : 'MOCK · Синтетические данные · без языковой модели · 0 платных запросов'
const apiPort = Number(process.env.AGENT_DEMO_API_PORT || 8291)
export default mergeConfig(base, defineConfig({
  root: fileURLToPath(new URL('../../frontend', import.meta.url)),
  envDir: root,
  cacheDir: `${root}/vite-cache`,
  define: { 'import.meta.env.VITE_API_URL': JSON.stringify('/api') },
  plugins: [{ name: 'mvp-mode-label', transformIndexHtml(html) {
    return html.replace('<body>', `<body><div role="note" style="position:relative;z-index:100;padding:4px 8px;font:13px/1.4 system-ui,sans-serif;background:#fff4bd;color:#17232e;text-align:center">${label}</div>`)
  } }],
  server: { host: '127.0.0.1', strictPort: true, proxy: {
    '/api': { target: `http://127.0.0.1:${apiPort}`, changeOrigin: true },
  } },
}))
