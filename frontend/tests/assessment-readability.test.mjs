import assert from 'node:assert/strict'
import { before, after, test } from 'node:test'
import { readFile } from 'node:fs/promises'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { I18nextProvider } from 'react-i18next'
import { createInstance } from 'i18next'
import { createTestServer } from './helpers/vite.mjs'
let server, Instructions, Rubric, Navigation, Session
const languages = new Map()
before(async () => {
  server = await createTestServer()
  Instructions = (await server.ssrLoadModule('/src/components/learning/AssignmentInstructions.jsx')).default
  Rubric = (await server.ssrLoadModule('/src/components/learning/AssignmentRubricFeedback.jsx')).default
  const quiz = await server.ssrLoadModule('/src/components/LessonQuiz.jsx')
  Navigation = quiz.QuizQuestionNavigation; Session = quiz.QuizSession
  for (const lang of ['ru', 'kk', 'en']) {
    const dict = JSON.parse(await readFile(new URL(`../src/i18n/locales/${lang}.json`, import.meta.url)))
    const i18n = createInstance(); await i18n.init({ lng: lang, resources: { [lang]: { translation: dict } }, interpolation: { escapeValue: false } }); languages.set(lang, i18n)
  }
})
after(async () => server?.close())
const render = (Component, props, lang = 'en') => renderToStaticMarkup(createElement(I18nextProvider, { i18n: languages.get(lang) }, createElement(Component, props)))
const decode = html => html.replace(/<[^>]*>/g, '').replace(/&(?:lt|gt|amp|quot|#x27);/g, value => ({ '&lt;': '<', '&gt;': '>', '&amp;': '&', '&quot;': '"', '&#x27;': "'" })[value])
const questions = Array.from({ length: 15 }, (_, i) => ({ id: i + 1, text: `Question ${i + 1}`, type: 'single', choices: [{ id: i * 10 + 1, text: 'A' }, { id: i * 10 + 2, text: 'B' }] }))

for (const lang of ['ru', 'kk', 'en']) test(`instructions preserve exact long plain text, whitespace, list markers and escaping in ${lang}`, () => {
  for (const description of ['Short instructions.', '\n\n  Leading text\r\n\r\n  - One\r\n  - Two\n\n', 'Материал Ә Ғ Қ Ң Ө Ұ Ү Һ І\n\n1. First\n2. Second\n\n<not-html> & "literal"\n' + 'Long instructions. '.repeat(200)]) {
    const assignment = { description }
    const before = JSON.stringify(assignment)
    const html = render(Instructions, { assignment }, lang)
    const inner = html.match(/class="assignment-instructions-text">([\s\S]*?)<\/div>/)[1]
    assert.equal(decode(inner), description)
    assert.equal(JSON.stringify(assignment), before)
    assert.doesNotMatch(html, /<not-html>/)
  }
  assert.doesNotThrow(() => render(Instructions, { assignment: {} }, lang))
})

for (const lang of ['ru', 'kk', 'en']) test(`rubric shows canonical criteria and one real total, with zero preserved in ${lang}`, () => {
  const scores = { completeness: 0, application: 10, quality: 20, documentation: 25 }
  const html = render(Rubric, { scores }, lang)
  const t = languages.get(lang).t.bind(languages.get(lang))
  for (const key of Object.keys(scores)) assert.ok(html.includes(t(`instructorStudio.assignmentReview.rubric.${key}`)))
  assert.ok(html.includes('0 / 25'))
  assert.equal(html.split(t('assignmentSubmission.rubricTotal', { total: 55 })).length - 1, 1)
  assert.equal((html.match(/<dt>/g) || []).length, 4)
})

test('partial/missing/invalid rubric data never invents a total or missing zero scores', () => {
  const t = languages.get('en').t.bind(languages.get('en'))
  const partial = render(Rubric, { scores: { quality: 15 } })
  assert.equal((partial.match(/<dt>/g) || []).length, 1)
  assert.ok(partial.includes('15 / 25'))
  assert.ok(partial.includes(t('assignmentSubmission.rubricPartial')))
  assert.ok(!partial.includes(t('assignmentSubmission.rubricTotal', { total: 15 })))
  for (const scores of [undefined, null, {}, [], { unknown: 20 }, { completeness: null, application: '20', quality: 26, documentation: -1 }]) assert.equal(render(Rubric, { scores }), '')
})

for (const lang of ['ru', 'kk', 'en']) test(`question map exposes all 15 targets and accurate current/answered states in ${lang}`, () => {
  const props = { questions, selections: { 1: [1], 3: [21] }, index: 2, compact: true, open: false, onToggle() {}, onNavigate() {} }
  const html = render(Navigation, props, lang)
  assert.doesNotMatch(html, /<details[^>]*open=/)
  assert.equal((html.match(/<button /g) || []).length, 15)
  assert.equal((html.match(/class="is-answered"/g) || []).length, 2)
  assert.equal((html.match(/class="is-unanswered"/g) || []).length, 13)
  assert.equal((html.match(/aria-current="step"/g) || []).length, 1)
  assert.ok(html.includes(languages.get(lang).t('quiz.questionNavLabel', { number: 3, status: languages.get(lang).t('quiz.answered') })))
  assert.match(render(Navigation, { ...props, open: true }, lang), /<details[^>]*open=""/)
  assert.match(render(Navigation, { ...props, compact: false }, lang), /<details[^>]*open=""/)
})

test('quiz summary uses real count/threshold and instructions remain available through disclosure', () => {
  const html = render(Session, { quiz: { id: 1, title: 'Synthetic 15 question quiz', instructions: 'Exact instructions', passing_percentage: 70, questions }, lessonId: 999 })
  assert.ok(html.includes('15 questions'))
  assert.ok(html.includes('70%'))
  assert.match(html, /<details class="quiz-guidance"><summary>/)
  assert.ok(html.includes('Exact instructions'))
  assert.ok(html.includes('Question 1 of 15'))
})

test('narrow assignment fieldset tracks and file controls can shrink below their intrinsic width', async () => {
  const css = await readFile(new URL('../src/pages/LessonView.css', import.meta.url), 'utf8')
  assert.match(css, /\.assignment-submission-fields \{ grid-template-columns: minmax\(0, 1fr\); \}/)
  assert.match(css, /\.assignment-submission-fields input\[type="file"\] \{ min-width: 0; width: 100%; max-width: 100%; box-sizing: border-box;/)
})

test('rubric score ranges can wrap at narrow widths and enlarged text without truncation', async () => {
  const css = await readFile(new URL('../src/components/learning/assignmentInstructions.css', import.meta.url), 'utf8')
  const rule = [...css.matchAll(/\.assignment-instructions-rubric dd \{([^}]+)\}/g)].at(-1)[1]
  assert.match(rule, /min-width: 0/)
  assert.match(rule, /max-width: 100%/)
  assert.match(rule, /flex-shrink: 1/)
  assert.match(rule, /overflow-wrap: anywhere/)
  assert.doesNotMatch(rule, /overflow: hidden|text-overflow|white-space: nowrap/)
  for (const lang of ['ru', 'kk', 'en']) {
    const html = render(Instructions, { assignment: { description: 'Fixture', learning_activity: 'final_media_project' } }, lang)
    assert.equal((html.match(/<dd>/g) || []).length, 4)
    assert.ok(html.includes(languages.get(lang).t('instructorStudio.assignmentAuthoring.scoreRange')))
  }
})


test('assignment headings inherit wrapping for long localized words at enlarged text sizes', async () => {
  const css = await readFile(new URL('../src/pages/LessonView.css', import.meta.url), 'utf8')
  assert.match(css, /\.lesson-material-assignments \{[^}]*overflow-wrap: anywhere/)
})


test('lesson completion copy can shrink and wrap with enlarged localized text', async () => {
  const css = await readFile(new URL('../src/pages/LessonView.css', import.meta.url), 'utf8')
  assert.match(css, /\.lesson-completion > div \{[^}]*min-width: 0;[^}]*overflow-wrap: anywhere/)
})


test('compact quiz position starts a separate wrapping line at enlarged text sizes', async () => {
  const css = await readFile(new URL('../src/components/LessonQuiz.css', import.meta.url), 'utf8')
  const rule = css.match(/\.quiz-question-map summary span \{([^}]+)\}/)[1]
  assert.match(rule, /display: block/)
  assert.match(rule, /overflow-wrap: anywhere/)
  assert.doesNotMatch(rule, /white-space: nowrap|overflow: hidden|margin-inline-start:/)
  for (const lang of ['ru', 'kk', 'en']) {
    const html = render(Navigation, { questions: questions.slice(0, 1), selections: {}, index: 0, compact: true, open: false, onToggle() {}, onNavigate() {} }, lang)
    assert.ok(html.includes(languages.get(lang).t('quiz.questionPosition', { number: 1, total: 1 })))
    assert.equal((html.match(/aria-current="step"/g) || []).length, 1)
  }
})
