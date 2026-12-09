import assert from 'node:assert/strict'
import { before, after, test } from 'node:test'
import { readFile } from 'node:fs/promises'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { MemoryRouter } from 'react-router-dom'
import { I18nextProvider } from 'react-i18next'
import { createInstance } from 'i18next'
import { loadProfile, profileAccessError } from '../src/utils/profileLoading.js'
import { createTestServer } from './helpers/vite.mjs'

const tick = () => new Promise(resolve => setImmediate(resolve))
function fixture() {
  let generation = 1
  const calls = [], account = [], enrollments = []
  const client = { get: (path, options) => new Promise((resolve, reject) => calls.push({ path, options, resolve, reject })) }
  const loader = loadProfile(client, { getGeneration: () => generation, onAccount: state => account.push(state), onEnrollments: state => enrollments.push(state) })
  return { calls, account, enrollments, loader, switchSession: () => generation++ }
}
const user = { username: 'Synthetic', role: 'student', email: '' }
const enrolled = [{ id: 1, course: { id: 1, title: 'Synthetic course', slug: 'synthetic', description: 'Instructions', direction: { name: 'AI' }, author: 'Author', level: 'beginner' }, progress_percent: 25, completed_lessons: 1, total_lessons: 4, is_completed: false, next_lesson_id: 2, next_lesson_title: 'Next lesson' }]
const fail = status => ({ response: { status } })

test('both resources start independently and publish without waiting for each other', async () => {
  const f = fixture(); await tick()
  assert.deepEqual(f.calls.map(c => c.path), ['/auth/me/', '/my/enrollments/'])
  f.calls[1].resolve({ data: enrolled }); await tick()
  assert.deepEqual(f.enrollments.at(-1), { data: enrolled, loading: false, error: null })
  assert.equal(f.account.at(-1).loading, true)
  f.calls[0].resolve({ data: user }); await f.loader.ready
  assert.equal(f.account.at(-1).data, user)
  f.loader.dispose()
})

test('enrollment failure retains successful account and is not an empty enrollment list', async () => {
  const f = fixture(); await tick()
  f.calls[0].resolve({ data: user }); f.calls[1].reject(fail(500)); await f.loader.ready
  assert.equal(f.account.at(-1).data, user)
  assert.equal(f.enrollments.at(-1).data, null)
  assert.equal(f.enrollments.at(-1).error.response.status, 500)
  f.loader.dispose()
})

test('account failure retains independently successful courses and progress', async () => {
  const f = fixture(); await tick()
  f.calls[0].reject(new Error('offline')); f.calls[1].resolve({ data: enrolled }); await f.loader.ready
  assert.ok(f.account.at(-1).error)
  assert.equal(f.enrollments.at(-1).data[0].progress_percent, 25)
  f.loader.dispose()
})

test('both failures have separate retryable states; retry only requests its own endpoint', async () => {
  const f = fixture(); await tick()
  f.calls.forEach(c => c.reject(fail(503))); await f.loader.ready
  assert.ok(f.account.at(-1).error); assert.ok(f.enrollments.at(-1).error)
  const retry = f.loader.retryAccount()
  assert.equal(f.loader.retryAccount(), retry, 'no concurrent duplicate retry')
  await tick(); assert.equal(f.calls.length, 3); assert.equal(f.calls[2].path, '/auth/me/')
  f.calls[2].resolve({ data: user }); await retry
  assert.equal(f.account.at(-1).data, user)
  assert.ok(f.enrollments.at(-1).error)
  f.loader.dispose()
})

test('background refresh retains confirmed data during loading and network errors', async () => {
  const f = fixture(); await tick()
  f.calls[0].resolve({ data: user }); f.calls[1].resolve({ data: enrolled }); await f.loader.ready
  const retry = f.loader.retryEnrollments()
  assert.equal(f.enrollments.at(-1).data, enrolled)
  assert.equal(f.enrollments.at(-1).loading, true)
  await tick(); assert.equal(f.calls.length, 3)
  f.calls[2].reject(new Error('network failure')); await retry
  assert.equal(f.enrollments.at(-1).data, enrolled)
  assert.equal(f.account.at(-1).data, user)
  f.loader.dispose()
})

for (const status of [401, 403]) test(`HTTP ${status} discards unavailable resource instead of showing stale authorized data`, async () => {
  const f = fixture(); await tick()
  f.calls[0].resolve({ data: user }); f.calls[1].resolve({ data: enrolled }); await f.loader.ready
  const retry = f.loader.retryEnrollments(); await tick()
  f.calls[2].reject(fail(status)); await retry
  assert.equal(f.enrollments.at(-1).data, null)
  assert.ok(profileAccessError(f.enrollments.at(-1).error))
  f.loader.dispose()
})

for (const action of ['logout', 'account switch']) test(`${action} ignores old results even if the adapter ignores abort`, async () => {
  const old = fixture(); await tick()
  const counts = [old.account.length, old.enrollments.length]
  old.switchSession()
  const next = fixture(); await tick()
  old.calls[0].resolve({ data: user }); old.calls[1].reject(fail(500)); await old.loader.ready
  assert.deepEqual([old.account.length, old.enrollments.length], counts)
  assert.equal(next.account.at(-1).data, null)
  await old.loader.retryAccount(); assert.equal(old.calls.length, 2)
  old.loader.dispose(); next.loader.dispose()
  next.calls.forEach(c => c.resolve({ data: [] })); await next.loader.ready
})

test('disposal aborts both requests and suppresses callbacks and future retries', async () => {
  const f = fixture(); await tick(); const counts = [f.account.length, f.enrollments.length]
  f.loader.dispose()
  assert.ok(f.calls.every(c => c.options.signal.aborted))
  f.calls.forEach(c => c.resolve({ data: user })); await f.loader.ready
  assert.deepEqual([f.account.length, f.enrollments.length], counts)
  await f.loader.retryEnrollments(); assert.equal(f.calls.length, 2)
})

let server, Sections, Profile, Dashboard, Continue, Card
const dictionaries = new Map()
before(async () => {
  server = await createTestServer()
  const module = await server.ssrLoadModule('/src/pages/Profile.jsx')
  Sections = module.ProfileLearningSections; Profile = module.default
  Dashboard = module.ProfileDashboard; Continue = module.ContinueLearning; Card = module.EnrollmentCard
  for (const language of ['ru', 'kk', 'en']) {
    const dict = JSON.parse(await readFile(new URL(`../src/i18n/locales/${language}.json`, import.meta.url)))
    const i18n = createInstance(); await i18n.init({ lng: language, resources: { [language]: { translation: dict } }, interpolation: { escapeValue: false } })
    dictionaries.set(language, i18n)
  }
})
after(async () => server?.close())
const render = (language, Component, props) => renderToStaticMarkup(createElement(I18nextProvider, { i18n: dictionaries.get(language) }, createElement(MemoryRouter, null, createElement(Component, props))))

for (const language of ['ru', 'kk', 'en']) test(`partial failure, empty, refresh and anonymous states are truthful in ${language}`, () => {
  const t = dictionaries.get(language).t.bind(dictionaries.get(language))
  const html = render(language, Sections, { error: fail(500), onRetry() {} })
  assert.ok(html.includes(t('profile.coursesError')))
  assert.ok(html.includes('profile-applications-title'))
  assert.ok(html.includes('my-certificates-title'))
  assert.ok(!html.includes(t('profile.emptyTitle')))
  assert.doesNotMatch(html, /href="\/login"/)
  const empty = render(language, Sections, { enrollments: [] })
  assert.ok(empty.includes(t('profile.emptyTitle')))
  const retained = render(language, Sections, { enrollments: enrolled, error: fail(500), loading: true })
  assert.ok(retained.includes('Synthetic course')); assert.ok(retained.includes(t('profile.lastConfirmed')))
  assert.match(retained, /aria-busy="true"/)
  const anonymous = render(language, Profile)
  assert.ok(anonymous.includes(t('profile.signIn')))
  assert.doesNotMatch(anonymous, /Synthetic|profile-applications-title|my-certificates-title/)
})

test('Profile resets its entire private subtree by auth generation and scopes retries without remounting activity', async () => {
  const source = await readFile(new URL('../src/pages/Profile.jsx', import.meta.url), 'utf8')
  assert.match(source, /session.authenticated \? <ProfileWorkspace key=\{session.generation\}/)
  assert.match(source, /getGeneration: \(\) => getAuthSession\(\).generation/)
  assert.match(source, /return \(\) => \{ loader.dispose\(\)/)
  assert.doesNotMatch(source, /Promise.all\(|ProfileLearningActivity key=/)
  assert.match(source, /onRetry=\{retryEnrollments\}/)
})


for (const language of ['ru', 'kk', 'en']) {
  test(`learning-first dashboard and accessible real progress in ${language}`, () => {
    const t = dictionaries.get(language).t.bind(dictionaries.get(language))
    const html = render(language, Dashboard, {
      accountState: { data: user, loading: false, error: null },
      enrollments: { data: enrolled, loading: false, error: null },
      retryAccount() {}, retryEnrollments() {},
    })
    const positions = ['<header class="profile-heading"', 'class="profile-resume"', 'class="profile-section-navigation"', 'id="profile-learning"',
      'class="profile-applications"', 'aria-labelledby="my-certificates-title"', 'class="profile-learning-activity"']
    for (const value of positions) assert.ok(html.includes(value), value)
    const ordered = positions.map(value => html.indexOf(value))
    assert.deepEqual(ordered, [...ordered].sort((a, b) => a - b))
    assert.ok(html.includes(t('profile.continueLesson', { course: 'Synthetic course', lesson: 'Next lesson' })))
    assert.equal((html.match(/<progress /g) || []).length, 1)
    assert.match(html, /max="100" value="25"/)
    assert.ok(html.includes(t('profile.progressLabel', { course: 'Synthetic course' })))
    assert.ok(html.includes(t('profile.lessonsCompleted', { completed: 1, total: 4 })))
    assert.doesNotMatch(html, /progress-ring|profile-course-reveal|profile\.noContinuation|profile\.continueLesson/)
    assert.match(html, /href="\/lessons\/2"/)
  })

  test(`account failure preserves course actions, section navigation and independent sections in ${language}`, () => {
    const t = dictionaries.get(language).t.bind(dictionaries.get(language))
    const html = render(language, Dashboard, {
      accountState: { data: null, loading: false, error: fail(500) },
      enrollments: { data: enrolled, loading: false, error: null },
      retryAccount() {}, retryEnrollments() {},
    })
    assert.ok(html.includes(t('profile.error')))
    assert.match(html, /href="\/lessons\/2"/)
    for (const id of ['profile-learning', 'profile-applications-title', 'my-certificates-title', 'profile-activity-title']) {
      assert.ok(html.includes(`href="#${id}"`))
      assert.ok(html.includes(`id="${id}"`))
    }
    assert.doesNotMatch(html, /href="#certificate-name-title"/)
  })

  test(`enrollment failure and loading never hide independent activity, applications or certificates in ${language}`, () => {
    const t = dictionaries.get(language).t.bind(dictionaries.get(language))
    for (const state of [{ data: null, loading: true, error: null }, { data: null, loading: false, error: fail(500) }]) {
      const html = render(language, Dashboard, { accountState: { data: user, loading: false, error: null }, enrollments: state })
      for (const id of ['profile-applications-title', 'my-certificates-title', 'profile-activity-title']) assert.ok(html.includes(`id="${id}"`))
      assert.doesNotMatch(html, /class="profile-resume"|<progress /)
      assert.ok(!html.includes(t('profile.emptyTitle')))
      if (state.error) assert.ok(html.includes(t('profile.coursesError')))
      else assert.match(html, /id="profile-learning"[^>]*aria-busy="true"/)
    }
  })
}

test('continuation uses actual API order and skips completed or absent next lessons without guessing', () => {
  const completed = { ...enrolled[0], id: 2, is_completed: true, next_lesson_id: null }
  const noLessons = { ...enrolled[0], id: 3, next_lesson_id: null }
  const missing = { ...enrolled[0], id: 4, next_lesson_id: undefined }
  const next = { ...enrolled[0], id: 5, next_lesson_id: 77, next_lesson_title: 'Actual next lesson' }
  const html = render('en', Continue, { enrollments: [completed, noLessons, missing, next, enrolled[0]] })
  assert.match(html, /href="\/lessons\/77"/)
  assert.doesNotMatch(html, /\/lessons\/(?:undefined|null|2)"/)
  assert.equal((html.match(/<progress /g) || []).length, 0)
  for (const data of [undefined, null, []]) assert.equal(render('en', Continue, { enrollments: data }), '')
  const retained = render('en', Continue, { enrollments: [next], error: fail(500) })
  assert.match(retained, /class="profile-resume-notice"/)
  assert.ok(retained.includes(dictionaries.get('en').t('profile.lastConfirmed')))
  const unavailable = render('en', Continue, { enrollments: [completed, noLessons] })
  assert.ok(unavailable.includes(dictionaries.get('en').t('profile.noContinuation')))
  assert.doesNotMatch(unavailable, /href="\/lessons\//)
})

test('all enrolled courses keep one progress indicator and their existing completion/continuation actions', () => {
  const done = { ...enrolled[0], id: 2, progress_percent: 100, completed_lessons: 4, is_completed: true, next_lesson_id: null }
  const empty = { ...enrolled[0], id: 3, progress_percent: 0, completed_lessons: 0, total_lessons: 0, next_lesson_id: undefined }
  const html = render('en', Sections, { enrollments: [enrolled[0], done, empty] })
  assert.equal((html.match(/class="profile-course-card"/g) || []).length, 3)
  assert.equal((html.match(/<progress /g) || []).length, 3)
  assert.doesNotMatch(html, /progress-ring|\/lessons\/undefined/)
  assert.ok(html.includes(dictionaries.get('en').t('profile.completed')))
  assert.ok(html.includes(dictionaries.get('en').t('profile.noLessons')))
  assert.ok(html.includes(dictionaries.get('en').t('profile.viewCurriculum')))
  const long = render('en', Card, { enrollment: { ...enrolled[0], course: { ...enrolled[0].course, title: 'Long title '.repeat(40) } } })
  assert.ok(long.includes('Long title '.repeat(40)))
})
