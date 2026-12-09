import assert from 'node:assert/strict'
import { before, after, test } from 'node:test'
import { readFile } from 'node:fs/promises'
import { createElement, Fragment } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { MemoryRouter } from 'react-router-dom'
import { I18nextProvider } from 'react-i18next'
import { createInstance } from 'i18next'
import { createTestServer } from './helpers/vite.mjs'
let server, Input, Attachments, WordImport
before(async () => {
  server = await createTestServer()
  Input = (await server.ssrLoadModule('/src/components/instructor/StudioShared.jsx')).Input
  Attachments = (await server.ssrLoadModule('/src/components/instructor/LessonAttachmentManager.jsx')).default
  WordImport = (await server.ssrLoadModule('/src/pages/instructor/WordImport.jsx')).default
})
after(async () => server?.close())

function attr(tag, name) { return tag.match(new RegExp(`${name}="([^"]+)"`))?.[1] }
function describedInputs(html) {
  const inputs = [...html.matchAll(/<input\b[^>]*type="file"[^>]*>/g)].map(m => m[0])
  assert.ok(inputs.length)
  for (const input of inputs) {
    const id = attr(input, 'id')
    assert.ok(html.includes(`for="${id}"`))
    const ids = attr(input, 'aria-describedby')?.split(' ')
    assert.ok(ids?.length)
    for (const description of ids) assert.ok(html.includes(`id="${description}"`), description)
  }
  const allIds = [...html.matchAll(/\bid="([^"]+)"/g)].map(m => m[1])
  assert.equal(new Set(allIds).size, allIds.length)
  return inputs
}
for (const language of ['ru', 'kk', 'en']) test(`Studio upload instructions retain labels and unique descriptions in ${language}`, async () => {
  const dict = JSON.parse(await readFile(new URL(`../src/i18n/locales/${language}.json`, import.meta.url)))
  const i18n = createInstance(); await i18n.init({ lng: language, resources: { [language]: { translation: dict } } })
  const render = children => renderToStaticMarkup(createElement(I18nextProvider, { i18n }, createElement(MemoryRouter, null, children)))
  const shared = render(createElement(Fragment, null,
    createElement('p', { id: 'existing-rule' }, 'Existing description'),
    ...[1, 2].map(key => createElement(Input, { key, type: 'file', label: `File ${key}`, hint: dict.instructorStudio.imageUploadRules, 'aria-describedby': 'existing-rule' }))))
  const inputs = describedInputs(shared)
  assert.equal(inputs.length, 2)
  assert.ok(inputs.every(tag => attr(tag, 'aria-describedby').includes('existing-rule')))
  assert.ok(shared.includes(dict.instructorStudio.imageUploadRules))
  const attachment = render(createElement(Attachments, { lesson: { id: 9, attachments: [], learning_content: { source_sections: [] } }, locked: false }))
  describedInputs(attachment)
  assert.ok(attachment.includes(dict.instructorStudio.attachmentUploadRules))
  assert.equal(attr(attachment.match(/<input\b[^>]*type="file"[^>]*>/)[0], 'accept'), '.mp3,.wav,.srt,.mp4,.vtt')
  const word = render(createElement(WordImport))
  describedInputs(word)
  assert.ok(word.includes(dict.instructorStudio.wordUploadRules))
  assert.ok(word.includes(dict.instructorStudio.previewOnly))
})
test('hint-free shared input preserves its existing description without invented ids', () => {
  const html = renderToStaticMarkup(createElement(Input, { label: 'File', type: 'file', 'aria-describedby': 'existing' }))
  assert.match(html, /aria-describedby="existing"/)
  assert.doesNotMatch(html, /-hint/)
})
