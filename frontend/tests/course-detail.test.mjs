import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { after, before, test } from 'node:test'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { MemoryRouter } from 'react-router-dom'
import { I18nextProvider } from 'react-i18next'
import { createInstance } from 'i18next'
import { createTestServer } from './helpers/vite.mjs'

let server
let CourseCurriculum
let CourseEnrollment
const translations = new Map()
const modules = [
  { id: 7, title: 'First module', order: 10, lessons: [
    { id: 31, title: 'First lesson', order: 1, text_content: 'Protected body must never be rendered' },
    { id: 32, title: 'Second lesson', order: 2 },
  ] },
  { id: 8, title: 'Second module', order: 20, lessons: [{ id: 33, title: 'Third lesson', order: 1 }] },
]

before(async () => {
  // Compile the real JSX with the already installed Vite; no DOM package or API calls.
  server = await createTestServer()
  CourseCurriculum = (await server.ssrLoadModule('/src/components/CourseCurriculum.jsx')).default
  CourseEnrollment = (await server.ssrLoadModule('/src/components/CourseEnrollment.jsx')).default
  for (const language of ['en', 'ru', 'kk']) {
    const dictionary = JSON.parse(await readFile(new URL(`../src/i18n/locales/${language}.json`, import.meta.url), 'utf8'))
    const instance = createInstance()
    await instance.init({ lng: language, resources: { [language]: { translation: dictionary } }, interpolation: { escapeValue: false } })
    translations.set(language, instance)
  }
})

after(async () => { await server?.close() })

function render(Component, props, language = 'en') {
  return renderToStaticMarkup(createElement(I18nextProvider, { i18n: translations.get(language) },
    createElement(MemoryRouter, null, createElement(Component, props)),
  ))
}

test('first module is expanded and other panels are inert and hidden from assistive technology', () => {
  const html = render(CourseCurriculum, { modules })
  assert.equal((html.match(/aria-expanded="true"/g) || []).length, 1)
  assert.equal((html.match(/aria-expanded="false"/g) || []).length, 1)
  assert.match(html, /aria-hidden="true" inert=""/)
  assert.match(html, /aria-controls="[^"]+-panel"/)
  assert.ok(html.indexOf('First module') < html.indexOf('Second module'))
  assert.match(html, />10<\/span>/)
  assert.match(html, />20<\/span>/)
})

test('public curriculum displays lesson titles and locks without protected lesson links or bodies', () => {
  const html = render(CourseCurriculum, { modules })
  assert.match(html, /First lesson/)
  assert.match(html, /Second lesson/)
  assert.match(html, /Course access required/)
  assert.doesNotMatch(html, /href="\/lessons\//)
  assert.doesNotMatch(html, /Protected body must never be rendered/)
})

test('confirmed course access enables lesson navigation without rendering lesson bodies', () => {
  const html = render(CourseCurriculum, { modules, canAccessLessons: true })
  for (const id of [31, 32, 33]) assert.match(html, new RegExp(`href="/lessons/${id}"`))
  assert.doesNotMatch(html, /curriculum-lesson-locked/)
  assert.doesNotMatch(html, /Protected body must never be rendered/)
})

test('module descriptions are optional and empty courses have a usable fallback', () => {
  const description = render(CourseCurriculum, { modules: [{ ...modules[0], description: 'Existing module description' }] })
  assert.match(description, /Existing module description/)
  const empty = render(CourseCurriculum, { modules: [] })
  assert.match(empty, /The curriculum will appear here/)
  assert.doesNotMatch(empty, /curriculum-module-toggle|Expand all|Collapse all/)
  const noLessons = render(CourseCurriculum, { modules: [{ ...modules[0], lessons: [] }] })
  assert.match(noLessons, /0 lessons/)
  assert.match(noLessons, /Lessons have not been added/)
})

for (const language of ['en', 'ru', 'kk']) {
  test(`curriculum controls and lesson counts use ${language} translations`, () => {
    const instance = translations.get(language)
    const html = render(CourseCurriculum, { modules }, language)
    assert.ok(html.includes(instance.t('courseOverview.expandAll')))
    assert.ok(html.includes(instance.t('courseOverview.lessonCount', { count: 2 })))
    assert.ok(html.includes(instance.t('courseOverview.lockedLesson')))
    assert.doesNotMatch(html, /courseOverview\./)
  })

  test(`existing anonymous enrollment state keeps its login link in ${language}`, () => {
    const course = { slug: 'test', title: 'Existing title', enrollment_mode: 'approval', modules }
    const html = render(CourseEnrollment, { course, authed: false, onEnrollmentChange: () => {} }, language)
    assert.match(html, /href="\/login\?returnTo=%2Fcourses%2Ftest"/)
    assert.doesNotMatch(html, /<form|<textarea/)
    assert.doesNotMatch(html, /enrollment\.[a-zA-Z]/)
  })
}

test('existing enrollment component waits for confirmed access before displaying an action', () => {
  const html = render(CourseEnrollment, {
    course: { slug: 'test', enrollment_mode: 'approval', modules }, authed: true, onEnrollmentChange: () => {},
  })
  assert.match(html, /role="status"/)
  assert.match(html, /Loading/)
  assert.doesNotMatch(html, /<button|<form|href="\/lessons\//)
})

test('open enrollment keeps the existing anonymous sign-in behavior', () => {
  const html = render(CourseEnrollment, {
    course: { slug: 'test', enrollment_mode: 'open', modules }, authed: false, onEnrollmentChange: () => {},
  })
  assert.match(html, /href="\/login\?returnTo=%2Fcourses%2Ftest"/)
  assert.match(html, /to start the course/)
})

test('module and lesson counts have correct Russian plural forms', () => {
  const instance = translations.get('ru')
  for (const [count, expected] of [[0, '0 модулей'], [1, '1 модуль'], [2, '2 модуля'], [5, '5 модулей']]) {
    assert.equal(instance.t('courseOverview.moduleCount', { count }), expected)
  }
  assert.equal(instance.t('courseOverview.lessonCount', { count: 21 }), '21 урок')
})

test('complete authorized curriculum retains all modules and lesson links without fabricated progress', () => {
  const complete = Array.from({ length: 6 }, (_, index) => ({ id: index + 1, order: index + 1,
    title: `Module ${index + 1}`, lessons: Array.from({ length: index === 5 ? 1 : 3 }, (_, j) => ({
      id: index * 3 + j + 1, title: `Lesson ${index * 3 + j + 1}`, order: j + 1,
    })),
  }))
  const authorized = render(CourseCurriculum, { modules: complete, canAccessLessons: true })
  const publicView = render(CourseCurriculum, { modules: complete, canAccessLessons: false })
  assert.equal((authorized.match(/class="curriculum-module-toggle"/g) || []).length, 6)
  assert.equal((authorized.match(/href="\/lessons\//g) || []).length, 16)
  assert.doesNotMatch(publicView, /href="\/lessons\//)
  assert.doesNotMatch(authorized + publicView, /aria-valuenow|0%|100%|completed/)
})

for (const language of ['en', 'ru', 'kk']) {
  test(`locked curriculum uses safe course login return and a translated description in ${language}`, () => {
    const html = render(CourseCurriculum, { modules, courseSlug: 'fixture-course' }, language)
    assert.equal((html.match(/href="\/login\?returnTo=%2Fcourses%2Ffixture-course"/g) || []).length, 3)
    assert.match(html, /aria-describedby="[^"]+-locked-hint"/)
    assert.ok(html.includes(translations.get(language).t('courseOverview.lockedSignIn')))
    assert.doesNotMatch(html, /href="\/lessons\/|Protected body|courseOverview\./)
  })

  test(`authenticated locked curriculum goes to existing access options in ${language}`, () => {
    const html = render(CourseCurriculum, { modules, authed: true, courseSlug: 'fixture-course' }, language)
    assert.equal((html.match(/href="#course-access"/g) || []).length, 3)
    assert.ok(html.includes(translations.get(language).t('courseOverview.lockedAccessOptions')))
    assert.doesNotMatch(html, /href="\/login|href="\/lessons\/|Protected body/)
  })
}

test('the existing course-access fragment target is focusable for native keyboard navigation', async () => {
  const source = await readFile(new URL('../src/pages/CourseDetail.jsx', import.meta.url), 'utf8')
  assert.match(source, /id="course-access" tabIndex=\{-1\} aria-labelledby="course-access-title"/)
})
