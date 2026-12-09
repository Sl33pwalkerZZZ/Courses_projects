import assert from 'node:assert/strict'
import{before,after,test}from'node:test'
import{readFile}from'node:fs/promises'
import{createElement as h}from'react'
import{renderToStaticMarkup}from'react-dom/server'
import{MemoryRouter,Routes,Route,Outlet}from'react-router-dom'
import{I18nextProvider}from'react-i18next'
import{createInstance}from'i18next'
import{createTestServer}from'./helpers/vite.mjs'
let server,Curriculum,Sections,Attachments
before(async()=>{server=await createTestServer();Curriculum=(await server.ssrLoadModule('/src/pages/instructor/Curriculum.jsx')).default;Sections=(await server.ssrLoadModule('/src/components/instructor/LessonSections.jsx')).default;Attachments=(await server.ssrLoadModule('/src/components/instructor/LessonAttachmentManager.jsx')).default})
after(async()=>server?.close())
const lesson={id:1,title:'Длинный урок Ә Ғ Қ Ң Ө Ұ Ү Һ І',order:1,text_content:'First\n\nText\n\nSecond\n\nText',learning_content:{source_sections:['First','Second'],objectives:[],interactions:[]},attachments:[{id:1,kind:'video',label:'Video fixture',filename:'v.mp4',after_section:'First'},{id:2,kind:'vtt',label:'Caption fixture',filename:'v.vtt',after_section:'First'},{id:3,kind:'srt',label:'Legacy fixture',filename:'legacy.srt',after_section:'Missing'}]}
for(const lang of ['ru','kk','en']){
 const i18n=createInstance();const setup=async()=>{const dict=JSON.parse(await readFile(new URL(`../src/i18n/locales/${lang}.json`,import.meta.url)));await i18n.init({lng:lang,resources:{[lang]:{translation:dict}},interpolation:{escapeValue:false}})}
 const render=(Component,props)=>renderToStaticMarkup(h(I18nextProvider,{i18n},h(MemoryRouter,null,h(Component,props))))
 test(`curriculum preserves real ordering and contextual labels in ${lang}`,async()=>{
  await setup();const course={id:1,is_published:false,modules:[{id:2,order:2,title:'Second module',lessons:[{...lesson,id:2}]},{id:1,order:1,title:'First module',lessons:[lesson]}]}
  const html=renderToStaticMarkup(h(I18nextProvider,{i18n},h(MemoryRouter,null,h(Routes,null,h(Route,{element:h(Outlet,{context:{course,reload(){}}})},h(Route,{index:true,element:h(Curriculum)}))))))
  assert.ok(html.indexOf('aria-label="First module"')<html.indexOf('aria-label="Second module"'))
  assert.ok(html.includes(i18n.t('studioEditors.moduleLessons',{module:'First module'})))
  assert.equal((html.match(/aria-expanded="false"/g)||[]).length,2)
  assert.ok(html.includes(lesson.title));assert.ok(!html.includes('data-active="true"'))
 })
 test(`attachment display preserves IDs, VTT pair and unresolved SRT in ${lang}`,async()=>{
  await setup();const html=render(Attachments,{lesson,locked:false,onSaved(){}})
  for(const text of ['v.mp4','v.vtt','legacy.srt','Caption fixture','Missing'])assert.ok(html.includes(text))
  assert.ok(html.includes(i18n.t('studioEditors.kind.video')));assert.ok(html.includes(i18n.t('instructorStudio.unresolvedPlacements')))
  assert.ok(html.includes(i18n.t('instructorStudio.placement.captions')))
  assert.equal((html.match(/class="instructor-attachment-placement"/g)||[]).length,3)
  assert.doesNotMatch(html,/\b(?:undefined|NaN|0 MB)\b/)
 })
 test(`plain lesson and actual empty attachments retain working editor affordances in ${lang}`,async()=>{
  await setup();const plain={...lesson,attachments:[],learning_content:{source_sections:[],objectives:[],interactions:[]}}
  const html=render(Attachments,{lesson:plain,locked:false,onSaved(){}})
  assert.ok(html.includes(i18n.t('studioEditors.noAttachments')));assert.match(html,/type="file"/)
  const sections=render(Sections,{form:{title:plain.title,text_content:plain.text_content,learning_content:plain.learning_content,section_inputs:[],section_new:{title:'',text:''}},lesson:plain,setForm(){}})
  assert.ok(sections.includes(i18n.t('instructorStudio.noStructuredSections')))
  assert.ok(sections.includes(i18n.t('instructorStudio.sectionCreation.existingText')))
 })
}
