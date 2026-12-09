import { test } from 'node:test'
import assert from 'node:assert/strict'
import { publicationKeys, publicationReadiness, publicationDestination, selectedAssessmentLesson } from '../src/utils/studioPublication.js'
const data = () => ({ is_published: false, requests: [], requirements: publicationKeys.map(key => ({key, met: !['source_reviewed','assessment_reviewed'].includes(key)})) })
test('exact seven server gates, explicit acknowledgements; no media/certificate requirements', () => {
 const d=data();assert.equal(publicationReadiness(d).ready,false)
 assert.equal(publicationReadiness(d,{source_reviewed:true,assessment_reviewed:true}).ready,true)
 assert.equal(publicationReadiness(d,{source_reviewed:'true',assessment_reviewed:true}).ready,false)
 for (const bad of [[],d.requirements.slice(1),[...d.requirements,d.requirements[0]],d.requirements.map(x=>({...x,met:'true'}))]) assert.equal(publicationReadiness({...d,requirements:bad},{source_reviewed:true,assessment_reviewed:true}).ready,false)
})
test('draft pending stale rejected published reflect supported states, not invented request status',()=>{
 const d=data();assert.equal(publicationReadiness(d).status,'draft')
 d.requests=[{id:2,status:'pending'}];let r=publicationReadiness(d,{assessment_reviewed:true});assert.equal(r.status,'pending');assert.equal(r.stale,true);assert.equal(r.ready,false)
 d.requirements.forEach(x=>x.met=true);assert.equal(publicationReadiness(d).stale,false)
 d.requests[0].status='rejected';assert.equal(publicationReadiness(d).status,'rejected')
 d.is_published=true;assert.equal(publicationReadiness(d).status,'published')
})
test('context picks only unique quiz or single lesson; ambiguous/missing falls back honestly',()=>{
 const c={id:7,modules:[{lessons:[{id:10},{id:11,quiz:{id:1}}]}]}
 assert.equal(publicationDestination(c,'assessment'),'/instructor/courses/7/assessment?lesson=11')
 c.modules[0].lessons[0].quiz={id:2};assert.equal(publicationDestination(c,'assessment'),'/instructor/courses/7/assessment')
 c.modules[0].lessons.forEach(x=>delete x.quiz);assert.equal(publicationDestination(c,'assessment'),'/instructor/courses/7/assessment')
 c.modules[0].lessons.pop();assert.equal(publicationDestination(c,'assessment'),'/instructor/courses/7/assessment?lesson=10')
 assert.equal(publicationDestination(c,'unknown'),null)
})
test('URL lesson scope rejects foreign, duplicated or stale identifiers across courses',()=>{
 const c={modules:[{lessons:[{id:11}]}]}
 assert.deepEqual(selectedAssessmentLesson(c,new URLSearchParams('lesson=11')),{lesson:'11',invalid:false})
 for(const query of ['lesson=99','lesson=11&lesson=11','lesson=undefined'])assert.deepEqual(selectedAssessmentLesson(c,new URLSearchParams(query)),{lesson:'',invalid:true})
 assert.deepEqual(selectedAssessmentLesson({modules:[]},new URLSearchParams('lesson=11')),{lesson:'',invalid:true})
 assert.deepEqual(selectedAssessmentLesson(c,new URLSearchParams()),{lesson:'',invalid:false})
})
