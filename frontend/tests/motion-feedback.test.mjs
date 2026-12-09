import assert from 'node:assert/strict'
import { before, after, test } from 'node:test'
import { readFile } from 'node:fs/promises'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { createInstance } from 'i18next'
import { I18nextProvider } from 'react-i18next'
import { createTestServer } from './helpers/vite.mjs'
import { studioSaveState } from '../src/utils/studioSaveFeedback.js'
import { courseMetadataDraft, acknowledgeCourseSave, courseMetadataEqual } from '../src/utils/studioCourseDraft.js'
import { quizDraft, assignmentDraft, acknowledgeAssessmentSave, assessmentEqual } from '../src/utils/studioAssessmentDraft.js'
let server, SaveStatus, Notice
before(async () => {
 server = await createTestServer()
 SaveStatus = (await server.ssrLoadModule('/src/components/instructor/SaveStatus.jsx')).default
 Notice = (await server.ssrLoadModule('/src/components/instructor/StudioShared.jsx')).Notice
})
after(async () => server?.close())
test('initial clean is neutral; newer dirty edits outrank saved feedback', () => {
 for (const [props, expected] of [[{},'clean'],[{dirty:true},'dirty'],[{busy:true,dirty:true,saved:true},'saving'],[{saved:true},'saved'],[{dirty:true,saved:true},'dirty'],[{error:'failed',dirty:true,saved:true},'error'],[{busy:true,error:'old'},'saving']]) assert.equal(studioSaveState(props),expected)
})
for (const lang of ['ru','kk','en']) test(`localized feedback has one status and one error authority in ${lang}`, async () => {
 const dict = JSON.parse(await readFile(new URL(`../src/i18n/locales/${lang}.json`,import.meta.url)))
 const i18n = createInstance(); await i18n.init({lng:lang,resources:{[lang]:{translation:dict}}})
 for (const [state,props,text] of [['clean',{},dict.studioAssessment.saved],['dirty',{dirty:true,saved:true},dict.studioAssessment.unsaved],['saving',{busy:true},dict.instructorStudio.saving],['saved',{saved:true},dict.studioFeedback.saved],['error',{error:true},dict.studioFeedback.notSaved]]) {
  const html = renderToStaticMarkup(createElement(I18nextProvider,{i18n},createElement(SaveStatus,{cleanKey:'studioAssessment.saved',dirtyKey:'studioAssessment.unsaved',...props})))
  assert.ok(html.includes(text)); assert.ok(html.includes(`data-state="${state}"`))
  assert.equal((html.match(/role="status"/g)||[]).length,1)
  assert.match(html,/aria-atomic="true"/); assert.match(html,/aria-hidden="true"/)
  assert.ok(html.includes(`aria-live="${state==='error'?'off':'polite'}"`))
  assert.doesNotMatch(html,/role="alert"|studioFeedback\./)
 }
 const notice = renderToStaticMarkup(createElement(Notice,{error:'Persistent failure'}))
 assert.equal((notice.match(/role="alert"/g)||[]).length,1);assert.ok(notice.includes('Persistent failure'));assert.doesNotMatch(notice,/role="status"/)
})
test('course acknowledgement cannot show saved for input typed during request', () => {
 const original=courseMetadataDraft({title:'Before',direction:1}),submitted={...original,title:'Submitted'},current={...submitted,title:'Newer'}
 const accepted=acknowledgeCourseSave(current,submitted,submitted)
 assert.equal(accepted.form.title,'Newer');assert.equal(studioSaveState({saved:true,dirty:!courseMetadataEqual(accepted.form,accepted.baseline)}),'dirty')
})
for (const shape of [quizDraft,assignmentDraft]) test(`${shape.name} failed/retried/newer snapshot feedback remains truthful`, () => {
 const key=shape===quizDraft?'instructions':'description',submitted=shape({[key]:'Submitted'}),newer={...submitted,[key]:'Newer'}
 const accepted=acknowledgeAssessmentSave(newer,submitted,submitted,shape)
 assert.equal(studioSaveState({saved:true,dirty:!assessmentEqual(accepted.form,accepted.baseline)}),'dirty')
 assert.equal(studioSaveState({error:'503',dirty:true}),'error')
 const retried=acknowledgeAssessmentSave(newer,newer,newer,shape)
 assert.equal(studioSaveState({saved:true,dirty:!assessmentEqual(retried.form,retried.baseline)}),'saved')
})
test('motion is opt-in and finite; completion cannot precede persistence', async () => {
 for (const path of ['../src/components/instructor/studio-feedback.css','../src/components/learning/AIGuide.css','../src/pages/LessonView.css']) assert.match(await readFile(new URL(path,import.meta.url),'utf8'),/prefers-reduced-motion: no-preference/)
 const css=await readFile(new URL('../src/components/instructor/studio-feedback.css',import.meta.url),'utf8')
 assert.doesNotMatch(css,/infinite|backdrop-filter|will-change|animation-delay/)
 const view=await readFile(new URL('../src/pages/LessonView.jsx',import.meta.url),'utf8')
 assert.doesNotMatch(view,/Celebration/);assert.match(view,/data-confirmed=\{celebrate && completed/)
 assert.ok(view.indexOf('await saveLessonCompletion(api, id)')<view.indexOf('setCelebrate(true)'))
})
