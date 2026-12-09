import assert from 'node:assert/strict'
import {before,after,test} from 'node:test'
import {readFile} from 'node:fs/promises'
import {createElement} from 'react'
import {renderToStaticMarkup} from 'react-dom/server'
import {MemoryRouter} from 'react-router-dom'
import {I18nextProvider} from 'react-i18next'
import {createInstance} from 'i18next'
import {createTestServer} from './helpers/vite.mjs'
let server,Dashboard
before(async()=>{server=await createTestServer();Dashboard=(await server.ssrLoadModule('/src/components/instructor/StudioDashboard.jsx')).default})
after(async()=>server?.close())
const ready=data=>({data,loading:false,error:'',reload(){}})
const course={id:77,title:'Длинное название Ә Ғ Қ Ң Ө Ұ Ү Һ І '.repeat(20),description:'Actual fixture',is_published:false,module_count:2,lesson_count:3}
for(const lang of ['ru','kk','en']){
 const i18n=createInstance()
 const setup=async()=>{const dict=JSON.parse(await readFile(new URL(`../src/i18n/locales/${lang}.json`,import.meta.url)));await i18n.init({lng:lang,resources:{[lang]:{translation:dict}},interpolation:{escapeValue:false}})}
 const render=props=>renderToStaticMarkup(createElement(I18nextProvider,{i18n},createElement(MemoryRouter,null,createElement(Dashboard,props))))
 test(`real queues precede courses and publication action respects moderator in ${lang}`,async()=>{
  await setup();for(const moderator of [false,true]){
   const html=render({moderator,metrics:ready({courses:1,published:0,drafts:1,pending_publications:2,pending_submissions:4}),projects:ready([course])})
   assert.ok(html.indexOf('studio-attention')<html.indexOf('studio-course-collection'))
   assert.match(html,/href="\/instructor\/submissions"/)
   assert.equal(html.includes('href="/instructor/reviews"'),moderator)
   assert.equal(html.includes(i18n.t('studioDashboard.awaitingModerator')),!moderator)
   assert.ok(html.includes(course.title));assert.match(html,/href="\/instructor\/courses\/77\/publication"/)
   assert.ok(html.includes(i18n.t('studioDashboard.statusHint')))
   assert.doesNotMatch(html,/studioDashboard\.|NaN|undefined/)
  }
 })
 test(`metrics failure/loading preserves real courses and retry in ${lang}`,async()=>{
  await setup();for(const state of [{loading:true},{error:'Queue failure'}]){
   const html=render({metrics:{...state,reload(){}},projects:ready([course])})
   assert.ok(html.includes(course.title));assert.doesNotMatch(html,/studio-attention/)
   assert.match(html,state.error?/role="alert"/:/role="status"/)
   if(state.error)assert.ok(html.includes(i18n.t('common.retry')))
  }
 })
 test(`course failure preserves queue actions and never becomes empty in ${lang}`,async()=>{
  await setup();const html=render({moderator:true,metrics:ready({pending_submissions:1,pending_publications:1}),projects:{error:'Courses failure',reload(){}}})
  assert.match(html,/href="\/instructor\/reviews"/);assert.match(html,/role="alert"/)
  assert.ok(!html.includes(i18n.t('instructorStudio.noCourses')))
 })
 test(`unknown/invalid counts do not become zero and empty state is truthful in ${lang}`,async()=>{
  await setup();for(const counts of [{},{pending_submissions:-1,pending_publications:'4'},{pending_submissions:NaN,pending_publications:.5}]){
   const html=render({moderator:true,metrics:ready(counts),projects:ready([])})
   assert.ok(html.includes(i18n.t('studioDashboard.countsUnavailable')));assert.doesNotMatch(html,/<dd>/)
   assert.ok(!html.includes(i18n.t('studioDashboard.noPending')));assert.ok(html.includes(i18n.t('instructorStudio.noCourses')))
  }
  const html=render({metrics:ready({pending_submissions:0,pending_publications:0}),projects:ready([])})
  assert.ok(html.includes(i18n.t('studioDashboard.noPending')))
  assert.ok(!html.includes(i18n.t('studioDashboard.reviewWork')))
 })
}
