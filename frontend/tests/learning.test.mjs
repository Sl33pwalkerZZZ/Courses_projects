import assert from 'node:assert/strict'
import { test, before, after } from 'node:test'
import { readFile } from 'node:fs/promises'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { I18nextProvider } from 'react-i18next'
import { createInstance } from 'i18next'
import { MemoryRouter } from 'react-router-dom'
import { createTestServer } from './helpers/vite.mjs'
import { createIntent, curriculumForm, curriculumSubmission, learningError, matchCourses, previewBlocks, runSeconds, runSteps, runTitle } from '../src/utils/learning.js'

const courses = [
  { id: 1, title: 'Python: первые шаги', description: 'Переменные и циклы' },
  { id: 2, title: 'Нейросети для презентаций', description: 'Слайды' },
]
test('ready courses are matched by subject, not by filler words', () => {
  assert.deepEqual(matchCourses(courses, 'Хочу изучить Python с нуля, 30 минут в день').map(row => row.id), [1])
  assert.deepEqual(matchCourses(courses, 'хочу изучить курс с нуля'), [])
  assert.deepEqual(matchCourses(courses, 'Создать презентацию').map(row => row.id), [2])
  assert.deepEqual(matchCourses(courses, 'Blender'), [])
  assert.deepEqual(matchCourses(null, 'Python'), [])
})

test('errors keep known codes and never show raw server text', () => {
  const failed = (status, data) => learningError({ response: { status, data } }).code
  assert.equal(failed(409, { error: 'approval_mismatch' }), 'approval_mismatch')
  assert.equal(failed(500, { error: 'Traceback: secret' }), 'server')
  assert.equal(failed(401, {}), 'access'); assert.equal(failed(404, {}), 'missing'); assert.equal(failed(400, { goal: ['x'] }), 'invalid')
  assert.equal(learningError(new Error('offline')).code, 'network')
})

test('run steps come from persisted events with outcome and duration', () => {
  const at = second => new Date(Date.UTC(2026, 0, 1, 0, 0, second)).toISOString()
  const events = [
    { sequence: 1, kind: 'tool.started', data: { tool: 'search_sources' }, created_at: at(0) },
    { sequence: 2, kind: 'tool.completed', data: { tool: 'search_sources', items: 4 }, created_at: at(2) },
    { sequence: 3, kind: 'tool.started', data: { tool: 'submit_unit' }, created_at: at(3) },
    { sequence: 4, kind: 'tool.rejected', data: { tool: 'submit_unit', code: 'quality_low' }, created_at: at(4) },
    { sequence: 5, kind: 'tool.started', data: { tool: 'submit_unit' }, created_at: at(5) },
  ]
  const steps = runSteps(events)
  assert.deepEqual(steps.map(step => step.state), ['done', 'corrected', 'active'])
  assert.equal(steps[0].items, 4); assert.equal(steps[0].seconds, 2); assert.equal(steps[1].code, 'quality_low')
  assert.equal(runSeconds(events), 5); assert.equal(runSeconds([]), 0)
})

test('the model instruction is not shown as a run title', () => {
  assert.equal(runTitle({ task: 'path_unit', goal: 'Prepare the lesson: Циклы: for' }), 'Циклы: for')
  assert.equal(runTitle({ task: 'chat', goal: 'Что такое: цикл' }), 'Что такое: цикл')
})

test('a retry keeps its idempotency key, a changed request or success gets a new one', () => {
  let count = 0
  const intent = createIntent(() => `key-${++count}`)
  assert.equal(intent.key({ a: 1 }), 'key-1'); assert.equal(intent.key({ a: 1 }), 'key-1')
  assert.equal(intent.key({ a: 2 }), 'key-2'); intent.done(); assert.equal(intent.key({ a: 2 }), 'key-3')
})

const outline = { key: 'u01', title: 'Циклы', summary: 'О циклах подробно', objectives: ['Писать for', 'Писать while'], minutes: 30, practice: 'exercise', module: 'Основы', source_ids: ['s1'] }
test('editing keeps lesson identity, adds new lessons without a key and drops blank lines', () => {
  const form = curriculumForm({ title: 'P', description: 'D', objectives: ['A'], questions: [], warnings: [], units: [outline] })
  form.units.push({ ...form.units[0], id: 'new', key: undefined, objectives: ' Один \n\n Два ', minutes: '45' })
  const { keys, curriculum } = curriculumSubmission(form)
  assert.deepEqual(keys, ['u01', null])
  assert.deepEqual(curriculum.units[1].objectives, ['Один', 'Два']); assert.equal(curriculum.units[1].minutes, 45)
  assert.ok(!('id' in curriculum.units[0]) && !('key' in curriculum.units[0]))
})

const quiz = { type: 'quiz', title: '', text: 'Что вернёт input()?', question_type: 'single', explanation: 'SECRET-EXPLANATION', evidence: 'SECRET-EVIDENCE',
  choices: [{ text: 'str', correct: true }, { text: 'int', correct: false }] }
test('instructor preview has the student block shape without the key marker', () => {
  const [block] = previewBlocks({ blocks: [quiz] })
  assert.deepEqual(block.choices, [{ id: 'a', text: 'str' }, { id: 'b', text: 'int' }])
})

const locales = ['ru', 'kk', 'en']
const dictionaries = Object.fromEntries(await Promise.all(locales.map(async lang => [lang, JSON.parse(await readFile(new URL(`../src/i18n/locales/${lang}.json`, import.meta.url)))])))
const keys = (value, prefix = '') => Object.entries(value).flatMap(([key, item]) => typeof item === 'object' ? keys(item, `${prefix}${key}.`) : [`${prefix}${key}`])
const plain = list => [...new Set(list.map(key => key.replace(/_(one|few|many|other)$/, '')))].sort()
test('generator texts exist in every language and are not empty', () => {
  for (const lang of locales) {
    assert.deepEqual(plain(keys(dictionaries[lang].architect)), plain(keys(dictionaries.ru.architect)))
    assert.deepEqual(keys(dictionaries[lang].agentActivity).sort(), keys(dictionaries.ru.agentActivity).sort())
  }
  for (const lang of locales) for (const value of JSON.stringify(dictionaries[lang].architect).match(/:""/g) || []) assert.fail(`${lang}${value}`)
})

let server
const modules = {}
before(async () => {
  server = await createTestServer()
  for (const [name, path] of Object.entries({ review: 'components/learning/CurriculumReview', blocks: 'components/learning/LessonBlocks', units: 'components/learning/PlanUnits',
    tutor: 'components/learning/TutorPanel', form: 'components/learning/PlanRequestForm', goal: 'components/learning/LearningGoal', shared: 'components/learning/LearningShared' })) {
    modules[name] = await server.ssrLoadModule(`/src/${path}.jsx`)
  }
})
after(async () => server?.close())

async function render(lang, element) {
  const i18n = createInstance()
  await i18n.init({ lng: lang, resources: { [lang]: { translation: dictionaries[lang] } }, interpolation: { escapeValue: false } })
  return renderToStaticMarkup(createElement(I18nextProvider, { i18n }, createElement(MemoryRouter, {}, element)))
}
const idle = { busy: '', error: null, run: assert.fail }
const source = { id: 's1', title: 'Документация', url: 'https://docs.python.org/3/', kind: 'curated' }
const plan = { id: 'p1', kind: 'personal', status: 'proposed', goal: 'Python', minutes: 30, level: 'beginner', language: 'ru', brief: { sources: ['curated'] }, auto_prepare: false,
  units: [{ key: 'u01', order: 1, outline, status: 'ready', version: 1, origin: 'mock', completed: false, required: 2, done: 1, error: '' },
    { key: 'u02', order: 2, outline: { ...outline, title: 'Функции' }, status: 'error', version: null, completed: false, required: 0, done: 0, error: 'provider_timeout' }],
  proposal: { number: 3, state: 'proposed', origin: 'mock', reason: 'Много ошибок', content_hash: 'h', sources: [source], catalog: [{ id: 1, slug: 'python', title: 'Python курс', level: 'beginner' }],
    content: { title: 'Программа', description: 'Описание', objectives: ['Цель'], questions: ['Какая версия?'], warnings: ['MOCK'], units: [outline] } } }

for (const lang of locales) test(`review, lessons, blocks and Tutor render without missing texts in ${lang}`, async () => {
  const blocks = [{ id: 'b01', type: 'explanation', title: 'Ввод', text: 'Абзац.\n\nВторой.' }, { id: 'b02', type: 'code_example', title: '', text: '', code: '<script>alert(1)</script>', code_language: 'python' },
    { ...previewBlocks({ blocks: [quiz] })[0], id: 'b03', explanation: undefined, evidence: undefined }, { id: 'b04', type: 'practice', title: 'Практика', text: 'Сделайте', steps: ['Первый шаг'] },
    { id: 'b05', type: 'resource', title: '', text: 'Подробнее', source_id: 's1' }, { id: 'b06', type: 'feedback', title: 'Итог', text: 'Готово' },
    { id: 'b07', type: 'diagram', title: 'Путь модели', text: '', steps: ['Tripo: создаёт модель', 'Импорт в Unity'] },
    { id: 'b08', type: 'image', title: '', text: 'Окно', source_id: 'image-1', media: { kind: 'image', url: 'https://raw.githubusercontent.com/a/b/HEAD/x.png', page: 'https://github.com/a/b', title: 'Scene view', credit: 'a/b, MIT' } },
    { id: 'b09', type: 'video', title: '', text: 'Смотрите импорт', source_id: 'video-1', media: { kind: 'video', url: 'https://www.youtube.com/watch?v=abcdefghijk', page: 'https://www.youtube.com/watch?v=abcdefghijk', title: 'Import', credit: 'Channel', minutes: 9, published: '2026-05' } },
    { id: 'b10', type: 'image', title: '', text: 'Нет', source_id: 'image-2', media: { kind: 'image', url: 'javascript:alert(1)', page: 'x', title: 'x', credit: 'x' } }]
  const html = (await Promise.all([
    render(lang, createElement(modules.review.default, { plan, base: '/x/', action: idle, onChange() {} })),
    render(lang, createElement(modules.review.default, { plan: { ...plan, status: 'active' }, base: '/x/', action: idle, onChange() {} })),
    render(lang, createElement(modules.units.default, { plan, base: '/x/', action: idle, onChange() {}, open: unit => createElement(modules.units.OpenUnit, { unit, to: '/learn' }) })),
    render(lang, createElement(modules.blocks.default, { blocks, sources: [source], version: 1, submitUrl: '/x/', onResult() {}, onHelp() {},
      attempts: { b03: { id: 9, is_correct: false, explanation: '', answer: { choices: ['b'] } } } })),
    render(lang, createElement(modules.tutor.default, { planUrl: '/learning/paths/p1/', mode: 'suggest', version: 1, submitUrl: '/x/', action: idle, run: null,
      suggestions: [{ id: 1, kind: 'path_change', origin: 'mock', content: { title: 'Новое', text: 'Причина' }, sources: [] }, { id: 2, kind: 'review', origin: 'mock', content: { unit_key: 'u01', title: 'Циклы', text: 'Повторите' }, sources: [] }] })),
    render(lang, createElement(modules.form.default, { course: true, onDone() {} })),
    render(lang, createElement(modules.shared.ModeNotice, { capabilities: { provider: 'mock', web_search: false } })),
    render(lang, createElement(modules.goal.default, { courses })),
  ])).join('\n')
  assert.doesNotMatch(html, /\b(architect|agentActivity|instructorStudio|levels)\.[a-zA-Z]/)
  assert.doesNotMatch(html, /SECRET-|<script>/)
  const marked = await render(lang, createElement(modules.blocks.Paragraphs, { text: 'Функция `print()` и **важно** <b>x</b> 2 ** 3 ** 2, 2**3**2' }))
  assert.match(marked, /<code[^>]*>print\(\)<\/code> и <strong>важно<\/strong> &lt;b&gt;x&lt;\/b&gt; 2 \*\* 3 \*\* 2, 2\*\*3\*\*2/)
  assert.match(html, /&lt;script&gt;/)
  assert.match(html, /href="https:\/\/docs\.python\.org\/3\/"[^>]*rel="noopener noreferrer"/)
  assert.match(html, /href="\/learn\/p1\/units\/u01"/); assert.match(html, /href="\/learn\/p1"/)
  assert.match(html, /<strong>Tripo<\/strong><span>создаёт модель<\/span>/)
  assert.match(html, /i\.ytimg\.com\/vi\/abcdefghijk/)
  assert.doesNotMatch(html, /<iframe|javascript:alert/)
  assert.match(html, /aria-live="polite"/)
})
