import assert from 'node:assert/strict'
import { test } from 'node:test'
import { readFile } from 'node:fs/promises'
import { courseMetadataDraft as draft, courseMetadataEqual as equal, acknowledgeCourseSave as saved } from '../src/utils/studioCourseDraft.js'
const course = { id: 1, title: 'Course', description: 'Text', direction: { id: 3 }, language: 'ru', level: 'beginner', enrollment_mode: 'approval' }
test('initial metadata and select representations are clean', () => {
  assert.ok(equal(draft(course), { ...course, direction: '3' }))
  assert.ok(equal(draft(course), { ...course, direction: 3 }))
  assert.equal(draft().direction, '')
})
for (const [key, value] of Object.entries({ title: 'Changed', description: 'New text', direction: '4', level: 'advanced', enrollment_mode: 'open', language: 'kk' })) test(`${key} edits become dirty and reverting becomes clean`, () => {
  const baseline = draft(course), edited = { ...baseline, [key]: value }
  assert.ok(!equal(edited, baseline)); assert.ok(equal({ ...edited, [key]: baseline[key] }, baseline))
})
test('successful save acknowledges server normalization and removes unrelated response fields', () => {
  const submitted = { ...draft(course), title: ' New title ' }
  const result = saved(submitted, submitted, { ...course, title: 'New title', modules: [] })
  assert.equal(result.form.title, 'New title'); assert.ok(equal(result.form, result.baseline)); assert.ok(!('modules' in result.form))
})
test('older successful save cannot clear newer edits or falsely mark them clean', async () => {
  const submitted = { ...draft(course), title: 'Submitted' }
  const current = { ...submitted, title: 'Newer', description: 'Typed during request' }
  const response = await Promise.resolve({ ...course, title: 'Submitted' })
  const result = saved(current, submitted, response)
  assert.deepEqual(result.form, current); assert.equal(result.baseline.title, 'Submitted'); assert.ok(!equal(result.form, result.baseline))
  assert.ok(equal(saved(current, current, current).form, current))
})
test('language, dirty copy and discard confirmation exist in RU/KK/EN without changing lesson copy', async () => {
  for (const lang of ['ru', 'kk', 'en']) {
    const dict = JSON.parse(await readFile(new URL(`../src/i18n/locales/${lang}.json`, import.meta.url)))
    for (const key of ['discardCourseChanges','courseUnsaved','courseSaved','discardLessonChanges']) assert.ok(dict.instructorStudio[key]?.trim())
    assert.notEqual(dict.instructorStudio.discardCourseChanges, dict.instructorStudio.discardLessonChanges)
  }
})


test('reverting to the pre-request baseline is not acknowledged as the newer server snapshot', () => {
  const original = draft(course), submitted = { ...original, title: 'Pending server title' }
  const result = saved(original, submitted, submitted)
  assert.equal(result.form.title, original.title)
  assert.ok(!equal(result.form, result.baseline))
})

test('first course creation acknowledges a clean normalized baseline before its intended redirect', () => {
  const submitted = { ...draft(), title: ' New synthetic course ', description: ' New instructions ', direction: '1' }
  const server = { ...submitted, id: 99, slug: 'new-synthetic-course', title: 'New synthetic course', description: 'New instructions', direction: { id: 1 }, is_published: false }
  const result = saved(submitted, submitted, server)
  assert.ok(equal(result.form, result.baseline))
  assert.equal(result.form.title, 'New synthetic course')
  assert.equal(result.form.description, 'New instructions')
  assert.equal(result.form.direction, '1')
  assert.ok(!('id' in result.form))
  assert.ok(!equal(draft(), result.baseline))
})
