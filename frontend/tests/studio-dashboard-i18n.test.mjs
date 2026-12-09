import assert from 'node:assert/strict'
import { before, after, test } from 'node:test'
import { createElement as h } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { MemoryRouter } from 'react-router-dom'
import { I18nextProvider } from 'react-i18next'
import { createTestServer } from './helpers/vite.mjs'
let server, Dashboard, i18n
const withDocument = async action => {
  const previous = globalThis.document
  globalThis.document = { documentElement: {}, querySelector: () => null }
  try { return await action() } finally {
    if (previous === undefined) delete globalThis.document
    else globalThis.document = previous
  }
}
before(async () => {
  server = await createTestServer()
  await withDocument(async () => {
    i18n = (await server.ssrLoadModule('/src/i18n/index.js')).default
    Dashboard = (await server.ssrLoadModule('/src/components/instructor/StudioDashboard.jsx')).default
  })
})
after(async () => server?.close())
const ready = data => ({ data, loading: false, error: '', reload() {} })
for (const [lang, attention, noPending, hint] of [
  ['ru', 'Требует внимания', 'Нет ожидающих проверки работ', '«Черновик» обозначает доступность курса.'],
  ['kk', 'Назар аударуды қажет етеді', 'Тексеруді күтетін жұмыстар', '«Жоба» курстың жариялану күйін білдіреді.'],
  ['en', 'Needs attention', 'No pending submissions', 'Draft describes publication visibility.'],
]) test(`actual application i18n bootstrap renders Dashboard without raw keys in ${lang}`, async () => {
  await withDocument(async () => {
    await i18n.changeLanguage(lang)
    const html = renderToStaticMarkup(h(I18nextProvider, { i18n }, h(MemoryRouter, null, h(Dashboard, {
      metrics: ready({ courses: 10, published: 1, drafts: 9, pending_submissions: 0, pending_publications: 0 }),
      projects: ready([{ id: 1, title: 'Fixture', is_published: false }]),
    }))))
    assert.doesNotMatch(html, /studioDashboard\.[A-Za-z]+/)
    for (const expected of [attention, noPending, hint]) assert.ok(html.includes(expected), expected)
    assert.match(html, /class="studio-course-summary"/)
    assert.ok(html.indexOf('studio-attention') < html.indexOf('studio-course-summary'))
    assert.ok(html.indexOf('studio-course-summary') < html.indexOf('studio-course-collection'))
  })
})
