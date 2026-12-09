import assert from 'node:assert/strict'
import { test } from 'node:test'
import { quizDraft, assignmentDraft, assessmentEqual as equal, acknowledgeAssessmentSave as saved } from '../src/utils/studioAssessmentDraft.js'
const quiz = { id: 7, title: 'Quiz', instructions: 'Instructions', passing_percentage: 70, is_published: false, questions: [{ id: 20, text: 'Q?', type: 'single', order: 1, explanation: 'Because', choices: [{ id: 8, text: 'A', is_correct: false }, { id: 9, text: 'B', is_correct: true }] }] }
test('quiz baseline contains only persisted editable fields without changing choice order/correctness', () => {
  const draft = quizDraft(quiz)
  assert.ok(!('id' in draft)); assert.ok(!('id' in draft.questions[0])); assert.ok(equal(draft, quizDraft({ ...quiz, id: 99 })))
  assert.deepEqual(draft.questions[0].choices, [{ text: 'A', is_correct: false }, { text: 'B', is_correct: true }])
})
for (const [key, value] of Object.entries({ title: 'Other', instructions: 'New instructions', passing_percentage: 85 })) test(`quiz ${key} edits/revert have meaningful dirty state`, () => {
  const draft = quizDraft(quiz); assert.ok(!equal(draft, { ...draft, [key]: value })); assert.ok(equal(draft, { ...draft, [key]: draft[key] }))
})
test('threshold strings compare to saved numbers; blank and fractional input remain real changes', () => {
  const draft = quizDraft(quiz)
  assert.ok(equal(draft, { ...draft, passing_percentage: '70' }))
  for (const v of ['', ' ', 70.5]) assert.ok(!equal(draft, { ...draft, passing_percentage: v }))
})
test('question, choice, explanation, correctness and order edits all remain dirty', () => {
  for (const mutate of [d => { d.questions[0].text = 'New' }, d => { d.questions[0].choices.reverse() }, d => { d.questions[0].choices[0].text = 'C' }, d => { d.questions[0].choices[0].is_correct = true }, d => { d.questions[0].explanation = 'New' }]) {
    const draft = quizDraft(quiz), changed = structuredClone(draft); mutate(changed); assert.ok(!equal(changed, draft))
  }
})
for (const [shape, initial] of [[quizDraft, quiz], [assignmentDraft, { type: 'file', description: 'Project', learning_activity: 'final_media_project' }]]) {
 test(`${shape.name} successful save normalizes baseline without taking server-only fields`, () => {
   const submitted = shape(initial), result = saved(submitted, submitted, { ...initial, id: 45 }, shape)
   assert.ok(equal(result.form, result.baseline)); assert.ok(!('id' in result.form))
 })
 test(`${shape.name} earlier save acknowledges submitted snapshot and preserves newer edits`, async () => {
   const submitted = shape(initial), newer = { ...submitted, [shape === quizDraft ? 'instructions' : 'description']: 'Typed while pending' }
   const result = saved(newer, submitted, await Promise.resolve(initial), shape)
   assert.deepEqual(result.form, newer); assert.ok(!equal(result.form, result.baseline))
   const reverted = saved(shape(initial), newer, newer, shape)
   assert.deepEqual(reverted.form, shape(initial)); assert.ok(!equal(reverted.form, reverted.baseline))
 })
}
test('new assignment clears only accepted draft; newer creation input stays dirty against empty baseline', () => {
 const submitted = assignmentDraft({ description: 'Create me' }), newer = { ...submitted, description: 'More work while pending' }
 assert.deepEqual(saved(submitted, submitted, undefined, assignmentDraft).form, assignmentDraft())
 const next = saved(newer, submitted, undefined, assignmentDraft)
 assert.deepEqual(next.form, newer); assert.ok(!equal(next.form, next.baseline))
})
test('assignment modes are meaningful while harmless outer whitespace is not', () => {
 const draft = assignmentDraft({ description: 'Practice' })
 assert.ok(equal(draft, { ...draft, description: ' Practice ' }))
 for (const change of [{ type: 'file' }, { learning_activity: 'final_media_project' }, { description: 'Other' }]) assert.ok(!equal(draft, { ...draft, ...change }))
})
test('new assessment guard/status/empty/history copy is complete in RU/KK/EN', async () => {
 const { readFile } = await import('node:fs/promises')
 for (const lang of ['ru','kk','en']) {
  const dict = JSON.parse(await readFile(new URL(`../src/i18n/locales/${lang}.json`,import.meta.url)))
  for (const key of ['discard','discardReview','unsaved','saved','submissionId','newerVersion','noQuestions']) assert.ok(dict.studioAssessment[key]?.trim(), `${lang} ${key}`)
 }
})
test('acknowledged review survives failed refresh without overwriting newer revisions or exposing reopened drafts', async () => {
 const { acknowledgedReview } = await import('../src/utils/studioAssessmentDraft.js')
 const row = { id:1,revision:0,status:'pending' }, approved = { id:1,revision:1,status:'approved' }
 assert.equal(acknowledgedReview(row,approved),approved)
 assert.equal(acknowledgedReview(approved,row),approved)
 assert.equal(acknowledgedReview(row,{id:2,revision:1,status:'approved'}),row)
 assert.equal(acknowledgedReview(row,{id:1,revision:1,status:'draft'}),row)
 assert.equal(acknowledgedReview(row,undefined),row)
})
