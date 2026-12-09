import SaveStatus from '../../components/instructor/SaveStatus'
import { hasPendingSection } from '../../utils/studioSections'
import { sectionMovesBlocked } from '../../utils/studioAttachmentPlacement'
import LessonSections from '../../components/instructor/LessonSections'
import { useEffect, useState } from 'react'
import { Link, useOutletContext } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import api from '../../api'
import Button from '../../components/ui/Button'
import ProtectedLessonImage from '../../components/ProtectedLessonImage'
import { Input, Select, Notice } from '../../components/instructor/StudioShared'
import { useStudioAction } from '../../components/instructor/useStudio'
import { moveStudioItem, prepareLearningContent } from '../../utils/instructorStudio'
import LearningContent from '../../components/learning/LearningContent'
import LessonAttachmentManager from '../../components/instructor/LessonAttachmentManager'
import { useLessonDraft, useDirtyLessonGuard } from '../../components/instructor/useLessonDraft'
import { draftPayload } from '../../utils/studioDraft'
import EducationalSections from '../../components/instructor/EducationalSections'

function Reorder({ items, index, path, onSaved, label, locked }) {
  const action = useStudioAction(), { t } = useTranslation()
  const move = offset => action.run(signal => api.post(path, { ids: moveStudioItem(items, index, offset).map(item => item.id) }, { signal }), onSaved, '')
  return <div className="instructor-reorder"><Button variant="ghost" disabled={locked || action.busy || index === 0} aria-label={`${t('instructorStudio.up')}: ${label}`} onClick={() => move(-1)}>↑</Button><Button variant="ghost" disabled={locked || action.busy || index === items.length - 1} aria-label={`${t('instructorStudio.down')}: ${label}`} onClick={() => move(1)}>↓</Button><Notice {...action} /></div>
}
function TitleForm({ path, initial = '', onSaved, label, create, locked }) {
  const [title, setTitle] = useState(initial), action = useStudioAction(), { t } = useTranslation()
  return <form className="instructor-inline-form" onSubmit={event => { event.preventDefault(); action.run(signal => create ? api.post(path, { title, text_content: '' }, { signal }) : api.patch(path, { title }, { signal }), data => { if (create) setTitle(''); onSaved(data) }) }}><Input label={label} disabled={locked || action.busy} value={title} onChange={event => setTitle(event.target.value)} required maxLength={255} /><Button type="submit" variant="secondary" disabled={locked || action.busy}>{t(create ? 'instructorStudio.add' : 'instructorStudio.save')}</Button><Notice {...action} /></form>
}
export default function Curriculum() {
  const { course, reload } = useOutletContext(), { t } = useTranslation()
  const [editing, setEditing] = useState(null)
  const [guard, setGuard] = useState(() => () => true)
  const selectLesson = id => { if (guard()) setEditing(id) }
  const modules = [...(course.modules || [])].sort((a, b) => a.order - b.order || a.id - b.id)
  return <div className="studio-curriculum"><p>{t(course.is_published ? 'instructorStudio.publishedLocked' : 'instructorStudio.curriculumHint')}</p>{modules.map((module, index) => <section className="instructor-panel studio-curriculum-module" key={module.id} aria-label={module.title}><div className="instructor-section-heading"><h3>{module.title}</h3><Reorder locked={course.is_published} items={modules} index={index} label={module.title} path={`/studio/courses/${course.id}/reorder/`} onSaved={reload} /></div><details><summary>{t('instructorStudio.renameModule')}</summary><TitleForm locked={course.is_published} path={`/studio/modules/${module.id}/`} initial={module.title} label={t('instructorStudio.moduleTitle')} onSaved={reload} /></details><ol className="instructor-lesson-list" aria-label={t('studioEditors.moduleLessons', { module: module.title })}>{[...(module.lessons || [])].sort((a, b) => a.order - b.order || a.id - b.id).map((lesson, lessonIndex, lessons) => <li key={lesson.id} value={lesson.order} data-active={editing === lesson.id}><div className="instructor-section-heading"><Button className="instructor-lesson-toggle" variant="ghost" onClick={() => selectLesson(editing === lesson.id ? null : lesson.id)} aria-expanded={editing === lesson.id} aria-controls={`studio-lesson-${lesson.id}`}><span className="instructor-lesson-order">{lesson.order}.</span><span>{lesson.title}</span><span className="instructor-lesson-edit">{t('instructorStudio.editLesson')}</span></Button><Reorder locked={course.is_published} items={lessons} index={lessonIndex} label={lesson.title} path={`/studio/modules/${module.id}/reorder/`} onSaved={reload} /></div><div id={`studio-lesson-${lesson.id}`}>{editing === lesson.id && <LessonEditor key={lesson.id} lesson={lesson} course={course} onSaved={reload} registerGuard={setGuard} />}</div></li>)}</ol><TitleForm locked={course.is_published} path={`/studio/modules/${module.id}/lessons/`} label={t('instructorStudio.lessonTitle')} create onSaved={reload} /></section>)}<section className="instructor-panel"><h3>{t('instructorStudio.addModule')}</h3><TitleForm locked={course.is_published} path={`/studio/courses/${course.id}/modules/`} label={t('instructorStudio.moduleTitle')} create onSaved={reload} /></section></div>
}
function LessonEditor({ lesson, course, onSaved, registerGuard }) {
  const { t } = useTranslation(), action = useStudioAction()
  const { form, setForm, dirty, acceptSave } = useLessonDraft(lesson, course.language || 'ru')
  const [moving, setMoving] = useState(false), [mediaResult, setMediaResult] = useState(null)
  const mediaLesson = mediaResult?.source === lesson ? { ...lesson, attachments: mediaResult.attachments } : lesson
  const confirmLeave = useDirtyLessonGuard(dirty || action.busy)
  // Store the callback, rather than invoke it as a state updater.
  useEffect(() => { registerGuard(() => confirmLeave); return () => registerGuard(() => () => true) }, [registerGuard, confirmLeave])
  const setContent = (key, value) => setForm(current => ({ ...current, learning_content: { ...current.learning_content, [key]: value } }))
  return <div className="instructor-lesson-editor" role="region" aria-label={`${t('instructorStudio.editLesson')}: ${lesson.title}`}><SaveStatus busy={action.busy} dirty={dirty} error={action.error} saved={Boolean(action.message)} cleanKey="studioEditors.lessonSaved" dirtyKey="studioEditors.lessonUnsaved" /><form className="instructor-form" onSubmit={event => { event.preventDefault(); const submitted = form; action.run(signal => api.patch(`/studio/lessons/${lesson.id}/`, draftPayload(submitted), { signal }), response => { acceptSave(submitted, response); onSaved(response) }) }}><fieldset disabled={course.is_published}><legend>{t('instructorStudio.edit')}</legend><Input label={t('instructorStudio.lessonTitle')} value={form.title} onChange={event => setForm({ ...form, title: event.target.value })} required /><LessonSections form={form} lesson={mediaLesson} setForm={setForm} disabled={moving} /><Input multiline rows={12} label={t('instructorStudio.lessonBody')} value={form.text_content} onChange={event => setForm({ ...form, text_content: event.target.value })} /><Input multiline label={t('instructorStudio.objectives')} value={form.learning_content.objectives.join('\n')} onChange={event => setContent('objectives', event.target.value.split('\n'))} /><h4>{t('instructorStudio.educationalSections')}</h4><p>{t('instructorStudio.sectionsHint')}</p><EducationalSections value={form.learning_content.interactions} onChange={value => setContent('interactions', value)} /></fieldset><Notice error={action.error} /><div className="instructor-actions"><Button type="submit" disabled={course.is_published || action.busy || moving || hasPendingSection(form) || form.section_inputs.some((title, i) => !title.trim() || title.trim() !== form.learning_content.source_sections[i])}>{t(action.busy ? 'instructorStudio.saving' : 'instructorStudio.saveDraft')}</Button><Link to={`/lessons/${lesson.id}`} state={{ courseSlug: course.slug, preview: true }}>{t('instructorStudio.previewSaved')}</Link></div></form><details><summary>{t('instructorStudio.previewSections')}</summary><LearningContent content={prepareLearningContent(form.learning_content)} /></details><LessonAttachmentManager lesson={mediaLesson} locked={course.is_published} onSaved={onSaved} movesBlocked={action.busy || sectionMovesBlocked(form, lesson)} onMoving={setMoving} onMoved={attachments => { setMediaResult({ source: lesson, attachments }); setForm(current => ({ ...current, section_aliases: [] })); onSaved() }} /><ImageManager language={course.language || 'ru'} locked={course.is_published} lesson={lesson} onSaved={onSaved} /></div>
}
function ImageManager({ lesson, onSaved, locked, language }) {
  const { t } = useTranslation(), action = useStudioAction()
  const [file, setFile] = useState(null), [alt, setAlt] = useState(''), [decorative, setDecorative] = useState(false)
  return <section><h4>{t('instructorStudio.images')}</h4><div className="instructor-images">{lesson.images?.map(image => <ProtectedLessonImage image={image} key={image.id} />)}</div><form className="instructor-form" onSubmit={event => { event.preventDefault(); if (!file) return; const body = new FormData(); body.append('image', file); body.append('alt_text', JSON.stringify({ [language]: decorative ? '' : alt })); body.append('decorative', String(decorative)); action.run(signal => api.post(`/studio/lessons/${lesson.id}/images/`, body, { signal }), onSaved) }}><fieldset disabled={locked || action.busy}><legend>{t('instructorStudio.images')}</legend><Input type="file" hint={t('instructorStudio.imageUploadRules')} accept="image/png,image/jpeg,image/webp" label={t('instructorStudio.imageFile')} required onChange={event => setFile(event.target.files[0] || null)} /><label className="instructor-check"><input type="checkbox" checked={decorative} onChange={event => setDecorative(event.target.checked)} />{t('instructorStudio.decorative')}</label><Input label={t('instructorStudio.imageDescription')} value={alt} required={!decorative} disabled={decorative} onChange={event => setAlt(event.target.value)} /><Notice {...action} /><Button type="submit" variant="secondary" disabled={action.busy}>{t('instructorStudio.upload')}</Button></fieldset></form></section>
}
export function LessonPicker({ course, value, onChange }) {
  const { t } = useTranslation()
  return <Select label={t('instructorStudio.chooseLesson')} value={value} onChange={event => onChange(event.target.value)} options={[{ value: '', label: t('instructorStudio.choose') }, ...(course.modules || []).flatMap(module => (module.lessons || []).map(lesson => ({ value: String(lesson.id), label: `${module.title} / ${lesson.title}` })))]} />
}
