import assert from 'node:assert/strict'
import { after, before, test } from 'node:test'
import { readFile } from 'node:fs/promises'
import { createElement, Fragment } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { I18nextProvider } from 'react-i18next'
import { createInstance } from 'i18next'
import { createTestServer } from './helpers/vite.mjs'
import { formatSubmissionTimestamps } from '../src/utils/assignmentSubmissionDates.js'

let server, AssignmentSubmission, RubricFeedback
const dictionaries = new Map()
before(async () => {
  server = await createTestServer()
  AssignmentSubmission = (await server.ssrLoadModule('/src/components/learning/AssignmentSubmission.jsx')).default
  RubricFeedback = (await server.ssrLoadModule('/src/components/learning/AssignmentRubricFeedback.jsx')).default
  for (const language of ['ru', 'kk', 'en']) {
    const dict = JSON.parse(await readFile(new URL(`../src/i18n/locales/${language}.json`, import.meta.url), 'utf8'))
    const instance = createInstance()
    await instance.init({ lng: language, resources: { [language]: { translation: dict } } })
    dictionaries.set(language, instance)
  }
})
after(async () => server?.close())

function render(language, preview = false) {
  return renderToStaticMarkup(createElement(I18nextProvider, { i18n: dictionaries.get(language) },
    createElement(AssignmentSubmission, { assignment: { id: 77, type: 'text', description: 'Fixture assignment instructions' }, preview })))
}

test('assignment preview keeps instructions visible and clearly read-only in all locales', () => {
  for (const language of ['ru', 'kk', 'en']) {
    const html = render(language, true)
    assert.match(html, /Fixture assignment instructions/)
    assert.ok(html.includes(dictionaries.get(language).t('assignmentSubmission.preview')))
    assert.doesNotMatch(html, /<form|Bearer|\/media\/|legacy-file/)
  }
})

test('student workflow is multipart, uses protected download APIs, and enforces visible upload limits', async () => {
  const source = await readFile(new URL('../src/components/learning/AssignmentSubmission.jsx', import.meta.url), 'utf8')
  assert.match(source, /new FormData\(\)/)
  assert.match(source, /body\.append\('files', file\)/)
  assert.match(source, /\/files\/\$\{attachment\.id\}\//)
  assert.match(source, /MAX_FILES|files\.length \+ selected\.length > 5/)
  assert.match(source, /VIDEO_FILE = 50 \* 1024 \* 1024/)
  assert.match(source, /TOTAL = 100 \* 1024 \* 1024/)
  assert.doesNotMatch(source, /\.file\.url|window\.location.*media/)
})

test('student assignment translations and reviewer reopen controls exist for RU, KK, EN', async () => {
  for (const language of ['ru', 'kk', 'en']) {
    const dict = JSON.parse(await readFile(new URL(`../src/i18n/locales/${language}.json`, import.meta.url), 'utf8'))
    for (const key of ['title', 'history', 'feedback', 'filesLabel', 'fileRules', 'submit', 'locked', 'accessError', 'submittedAt', 'reviewedAt']) {
      assert.ok(dict.assignmentSubmission[key], `${language}.${key}`)
    }
    assert.ok(dict.instructorStudio.assignmentReview.reopen)
  }
})

test('submission date is shown without inventing a review date while review is pending', () => {
  const dates = formatSubmissionTimestamps({ submitted_at: '2026-11-10T09:15:00Z', reviewed_at: null }, 'ru')
  assert.ok(dates.submittedAt)
  assert.equal(dates.submittedAt.dateTime, '2026-11-10T09:15:00.000Z')
  assert.equal(dates.reviewedAt, null)
})

test('reviewed submission formats its own submission and review timestamps', () => {
  const dates = formatSubmissionTimestamps({
    submitted_at: '2026-11-10T09:15:00Z',
    reviewed_at: '2026-11-11T12:45:00+00:00',
  }, 'en')
  assert.equal(dates.submittedAt.dateTime, '2026-11-10T09:15:00.000Z')
  assert.equal(dates.reviewedAt.dateTime, '2026-11-11T12:45:00.000Z')
  assert.ok(dates.submittedAt.label)
  assert.ok(dates.reviewedAt.label)
})

test('each revision formats its own timestamps rather than sharing the latest revision dates', () => {
  const versions = [
    { submitted_at: '2026-10-01T08:00:00Z', reviewed_at: '2026-10-02T08:00:00Z' },
    { submitted_at: '2026-10-05T08:00:00Z', reviewed_at: null },
  ].map(version => formatSubmissionTimestamps(version, 'en'))
  assert.equal(versions[0].submittedAt.dateTime, '2026-10-01T08:00:00.000Z')
  assert.equal(versions[0].reviewedAt.dateTime, '2026-10-02T08:00:00.000Z')
  assert.equal(versions[1].submittedAt.dateTime, '2026-10-05T08:00:00.000Z')
  assert.equal(versions[1].reviewedAt, null)
})

test('missing and malformed timestamps are omitted safely', () => {
  assert.deepEqual(formatSubmissionTimestamps({}, 'en'), { submittedAt: null, reviewedAt: null })
  const reviewOnly = formatSubmissionTimestamps({ reviewed_at: '2026-11-11T12:45:00Z' }, 'en')
  assert.equal(reviewOnly.submittedAt, null)
  assert.ok(reviewOnly.reviewedAt)
  assert.deepEqual(formatSubmissionTimestamps({ submitted_at: 'not-a-timestamp', reviewed_at: '2026-02-30T12:00:00Z' }, 'en'), {
    submittedAt: null,
    reviewedAt: null,
  })
})

test('date labels and timestamp formatting follow RU, KK and EN localization', async () => {
  const labels = []
  const dates = []
  for (const language of ['ru', 'kk', 'en']) {
    const dict = JSON.parse(await readFile(new URL(`../src/i18n/locales/${language}.json`, import.meta.url), 'utf8'))
    labels.push(dict.assignmentSubmission.submittedAt, dict.assignmentSubmission.reviewedAt)
    dates.push(formatSubmissionTimestamps({ submitted_at: '2026-11-10T09:15:00Z' }, language).submittedAt.label)
  }
  assert.equal(new Set(labels).size, 6)
  assert.ok(dates.every(Boolean))
  assert.equal(new Set(dates).size, 3)

  const component = await readFile(new URL('../src/components/learning/AssignmentSubmission.jsx', import.meta.url), 'utf8')
  assert.match(component, /formatSubmissionTimestamps\(item, i18n\.resolvedLanguage\)/)
  assert.match(component, /dates\.submittedAt &&/)
  assert.match(component, /dates\.reviewedAt &&/)
})

// Exercise the actual component handlers with deterministic hooks and a deferred API.
// No browser/DOM dependency or production endpoint is involved.
async function submissionFixture({ language = 'en', source, initialHistory = [] } = {}) {
  const { transformWithOxc } = await import('vite')
  source ??= await readFile(new URL('../src/components/learning/AssignmentSubmission.jsx', import.meta.url), 'utf8')
  const { code } = await transformWithOxc(source.replace(/^import .*\n/gm, '').replace('export default function', 'function'),
    'AssignmentSubmission.jsx', { jsx: { runtime: 'classic' } })
  const slots = [], effects = [], cleanups = [], posts = []
  let cursor = 0, first = true, history = initialHistory
  const slot = init => { const index = cursor++; if (!(index in slots)) slots[index] = init(); return index }
  const useState = initial => {
    const index = slot(() => typeof initial === 'function' ? initial() : initial)
    return [slots[index], value => { slots[index] = typeof value === 'function' ? value(slots[index]) : value }]
  }
  const useRef = initial => slots[slot(() => ({ current: initial }))]
  const client = {
    get: async () => ({ data: { submissions: history } }),
    post: (...args) => new Promise((resolve, reject) => posts.push({ args, resolve, reject })),
  }
  const Form = new Function('React', 'useState', 'useRef', 'useCallback', 'useEffect', 'useId',
    'useTranslation', 'api', 'AssignmentInstructions', 'formatSubmissionTimestamps', 'AssignmentRubricFeedback', `${code}\nreturn AssignmentSubmissionForm`)(
    { createElement, Fragment }, useState, useRef, cb => cb, cb => { if (first) effects.push(cb) }, () => 'submission-fixture',
    () => ({ t: dictionaries.get(language).t.bind(dictionaries.get(language)), i18n: dictionaries.get(language) }),
    client, ({ assignment }) => createElement('p', null, assignment.description), formatSubmissionTimestamps,
    props => createElement(I18nextProvider, { i18n: dictionaries.get(language) }, createElement(RubricFeedback, props)))
  let tree
  const render = () => {
    cursor = 0
    tree = Form({ assignment: { id: 77, type: 'text', description: 'Fixture instructions' } })
    first = false
    return tree
  }
  const nodes = type => {
    const walk = node => {
      if (!node || typeof node !== 'object') return []
      return [...(node.type === type ? [node] : []), ...[node.props?.children].flat(Infinity).flatMap(walk)]
    }
    return walk(tree)
  }
  const flush = () => new Promise(resolve => setImmediate(resolve))
  render()
  effects.forEach(effect => cleanups.push(effect()))
  await flush(); render()
  return { render, nodes, posts, flush, unmount: () => cleanups.forEach(cleanup => cleanup?.()),
    history: value => { history = value }, text: value => nodes('textarea')[0].props.onChange({ target: { value } }),
    files: value => nodes('input')[0].props.onChange({ target: { files: value, value: '' } }),
    submit: () => nodes('form')[0].props.onSubmit({ preventDefault() {} }) }
}

function selectedFile() { return new File(['synthetic document'], 'draft.txt', { type: 'text/plain' }) }

test('successful submission sends the selected snapshot once and refreshes history', async () => {
  const f = await submissionFixture()
  f.text('My original answer'); f.render(); f.files([selectedFile()]); f.render()
  const pending = f.submit()
  assert.equal(f.posts.length, 1)
  assert.equal(f.posts[0].args[1].get('content'), 'My original answer')
  assert.equal(f.posts[0].args[1].getAll('files')[0].name, 'draft.txt')
  f.history([{ id: 1, status: 'submitted', content: 'My original answer' }])
  f.posts[0].resolve({ data: {} }); await pending; f.render()
  assert.equal(f.nodes('form').length, 0)
  assert.match(renderToStaticMarkup(f.render()), /My original answer/)
  f.unmount()
})

test('failed submission keeps draft text/files, unlocks controls, and allows retry', async () => {
  const f = await submissionFixture()
  f.text('Keep me'); f.render(); f.files([selectedFile()]); f.render()
  const pending = f.submit(); f.render()
  f.posts[0].reject({ response: { status: 500 } }); await pending; f.render()
  assert.equal(f.nodes('textarea')[0].props.value, 'Keep me')
  assert.match(renderToStaticMarkup(f.render()), /draft.txt/)
  assert.equal(f.nodes('fieldset')[0].props.disabled, false)
  const retry = f.submit(); assert.equal(f.posts.length, 2)
  f.posts[1].reject(new Error('offline')); await retry; f.unmount()
})

test('pending state blocks text/file changes and removal and prevents same-tick duplicate submit', async () => {
  const f = await submissionFixture()
  f.text('Snapshot'); f.render(); f.files([selectedFile()]); f.render()
  const oldRemove = f.nodes('button').find(node => node.props.children === dictionaries.get('en').t('assignmentSubmission.removeFile'))
  const submit = f.submit
  const pending = submit(); await submit()
  assert.equal(f.posts.length, 1, 'synchronous guard must work before React rerenders')
  f.render()
  assert.equal(f.nodes('fieldset')[0].props.disabled, true)
  f.text('Unexpected new text'); f.files([new File(['x'], 'new.txt')]); oldRemove.props.onClick(); f.render()
  assert.equal(f.nodes('textarea')[0].props.value, 'Snapshot')
  assert.match(renderToStaticMarkup(f.render()), /draft.txt/)
  assert.doesNotMatch(renderToStaticMarkup(f.render()), /new.txt/)
  f.posts[0].reject(new Error('offline')); await pending; f.unmount()
})

test('files can be selected/removed before submission and validation remains intact', async () => {
  const f = await submissionFixture()
  f.files([selectedFile()]); f.render()
  assert.match(renderToStaticMarkup(f.render()), /draft.txt/)
  f.nodes('button').find(node => node.props.children === dictionaries.get('en').t('assignmentSubmission.removeFile')).props.onClick()
  f.render(); assert.doesNotMatch(renderToStaticMarkup(f.render()), /draft.txt/)
  f.files([new File(['x'], 'unsafe.zip')]); f.render()
  assert.match(renderToStaticMarkup(f.render()), new RegExp(dictionaries.get('en').t('assignmentSubmission.error.fileType')))
  await f.submit(); assert.equal(f.posts.length, 0)
  f.unmount()
})

test('unmount aborts pending submission; late old-session result cannot clear a new draft', async () => {
  const old = await submissionFixture()
  old.text('Account A'); old.render(); const pending = old.submit()
  const signal = old.posts[0].args[2].signal
  old.unmount(); assert.equal(signal.aborted, true)
  const next = await submissionFixture()
  next.text('Account B'); next.render()
  old.posts[0].resolve({ data: {} }); await pending
  assert.equal(next.nodes('textarea')[0].props.value, 'Account B')
  assert.equal(next.posts.length, 0)
  next.unmount()
})

test('request cancellation retains the current draft and releases the pending lock', async () => {
  const f = await submissionFixture()
  f.text('Still here'); f.render(); const pending = f.submit()
  f.posts[0].reject({ code: 'ERR_CANCELED' }); await pending; f.render()
  assert.equal(f.nodes('textarea')[0].props.value, 'Still here')
  assert.equal(f.nodes('fieldset')[0].props.disabled, false)
  f.unmount()
})

for (const language of ['ru', 'kk', 'en']) test(`pending form has native disabled controls and a localized live status in ${language}`, async () => {
  const f = await submissionFixture({ language })
  f.text('Answer'); f.render(); const pending = f.submit(); f.render()
  assert.equal(f.nodes('form')[0].props['aria-busy'], true)
  assert.equal(f.nodes('fieldset')[0].props.disabled, true)
  const statuses = f.nodes('p').filter(node => node.props.role === 'status')
  assert.ok(statuses.some(node => node.props.children === dictionaries.get(language).t('assignmentSubmission.pending')))
  const html = renderToStaticMarkup(f.render())
  assert.match(html, /<fieldset[^>]*disabled=""/)
  assert.match(html, /<legend class="sr-only">/)
  f.posts[0].reject(new Error('offline')); await pending; f.unmount()
})

test('approved history and feedback stay visible without an editable submission form', async () => {
  const f = await submissionFixture({ initialHistory: [{ id: 5, status: 'approved', content: 'Approved work', feedback: 'Accepted feedback', rubric_scores: { quality: 25 }, submitted_at: '2026-11-10T09:15:00Z' }] })
  assert.equal(f.nodes('form').length, 0)
  const html = renderToStaticMarkup(f.render())
  for (const text of ['Approved work', 'Accepted feedback', dictionaries.get('en').t('assignmentSubmission.locked')]) assert.ok(html.includes(text))
  assert.match(html, /2026-11-10T09:15:00.000Z/)
  f.unmount()
})

for (const language of ['ru', 'kk', 'en']) test(`file removal identifies its filename accessibly in ${language}`, async () => {
  const f = await submissionFixture({ language })
  f.files([selectedFile()]); f.render()
  const button = f.nodes('button').find(node => node.props.children === dictionaries.get(language).t('assignmentSubmission.removeFile'))
  assert.equal(button.props['aria-label'], dictionaries.get(language).t('assignmentSubmission.removeFileNamed', { filename: 'draft.txt' }))
  button.props.onClick(); f.render()
  assert.doesNotMatch(renderToStaticMarkup(f.render()), /draft.txt/)
  f.unmount()
})

test('each history revision retains its own rubric, dates and long instructor feedback', async () => {
  const f = await submissionFixture({ initialHistory: [
    { id: 81, status: 'rejected', feedback: 'Revise\n' + 'Comment '.repeat(60), rubric_scores: { completeness: 10, application: 11, quality: 12, documentation: 13 }, submitted_at: '2026-10-01T08:00:00Z', reviewed_at: '2026-10-02T08:00:00Z' },
    { id: 82, status: 'approved', feedback: 'Accepted revision', rubric_scores: { completeness: 20, application: 21, quality: 22, documentation: 23 }, submitted_at: '2026-10-03T08:00:00Z', reviewed_at: '2026-10-04T08:00:00Z' },
  ] })
  const rows = f.nodes('li')
  assert.equal(rows.length, 2)
  const [first, second] = rows.map(row => renderToStaticMarkup(row))
  for (const value of ['10 / 25', '11 / 25', '12 / 25', '13 / 25', '2026-10-02T08:00:00.000Z', 'Revise']) assert.ok(first.includes(value), value)
  for (const value of ['20 / 25', '21 / 25', '22 / 25', '23 / 25', '2026-10-04T08:00:00.000Z', 'Accepted revision']) assert.ok(second.includes(value), value)
  assert.ok(first.includes(dictionaries.get('en').t('assignmentSubmission.rubricTotal', { total: 46 })))
  assert.ok(second.includes(dictionaries.get('en').t('assignmentSubmission.rubricTotal', { total: 86 })))
  assert.doesNotMatch(first, /Accepted revision/)
  assert.equal(f.nodes('form').length, 0)
  f.unmount()
})

test('file input describes its actual visible rules in every locale', async () => {
  for (const language of ['ru', 'kk', 'en']) {
    const f = await submissionFixture({ language })
    const input = f.nodes('input')[0]
    const rules = f.nodes('p').find(node => node.props.id === input.props['aria-describedby'])
    assert.equal(rules.props.children, dictionaries.get(language).t('assignmentSubmission.fileRules'))
    assert.equal(input.props['aria-invalid'], undefined)
    f.unmount()
  }
})

test('file validation adds the real error description and clears it after a valid selection', async () => {
  const f = await submissionFixture()
  f.files([new File(['unsupported'], 'script.html', { type: 'text/html' })]); f.render()
  const input = f.nodes('input')[0]
  assert.equal(input.props['aria-invalid'], true)
  const ids = input.props['aria-describedby'].split(' ')
  assert.equal(ids.length, 2)
  for (const id of ids) assert.ok(f.nodes('p').some(node => node.props.id === id))
  assert.equal(f.nodes('p').find(node => node.props.id === ids[1]).props.role, 'alert')
  f.files([selectedFile()]); f.render()
  assert.equal(f.nodes('input')[0].props['aria-invalid'], undefined)
  assert.equal(f.nodes('input')[0].props['aria-describedby'].split(' ').length, 1)
  f.unmount()
})

test('a network submission failure is not misreported as an invalid file', async () => {
  const f = await submissionFixture()
  f.files([selectedFile()]); f.render()
  const pending = f.submit()
  f.posts[0].reject(new Error('Network unavailable')); await pending; f.render()
  assert.equal(f.nodes('input')[0].props['aria-invalid'], undefined)
  assert.equal(f.nodes('input')[0].props['aria-describedby'].split(' ').length, 1)
  assert.equal(f.nodes('p').filter(node => node.props.role === 'alert').length, 1)
  f.unmount()
})
