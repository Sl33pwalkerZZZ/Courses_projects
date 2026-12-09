import SaveStatus from '../../components/instructor/SaveStatus'
import { useEffect, useState } from 'react'
import { NavLink, Outlet, useNavigate, useOutletContext, useParams } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import api from '../../api'
import Button from '../../components/ui/Button'
import { Input, Select, Notice, ResourceState } from '../../components/instructor/StudioShared'
import { useStudioAction, useStudioResource } from '../../components/instructor/useStudio'
import StudioDashboard, { StudioDataState, StudioEntrance, StudioPageHeading } from '../../components/instructor/StudioDashboard'
import StudioCourseCollection from '../../components/instructor/StudioCourseCollection'
import { useCourseMetadataDraft } from '../../components/instructor/useCourseMetadataDraft'
import { useStudioDraftGuard } from '../../components/instructor/useLessonDraft'
import './studio-editors.css'
import { studioList } from '../../utils/instructorStudio'

export function Dashboard() {
  const { identity } = useOutletContext()
  const metrics = useStudioResource('/studio/dashboard/')
  const projects = useStudioResource('/studio/courses/')
  return <StudioDashboard metrics={metrics} projects={projects} moderator={identity.is_moderator} />
}
export function CourseList() {
  const { identity } = useOutletContext()
  const { t } = useTranslation()
  const resource = useStudioResource('/studio/courses/')
  return <StudioEntrance><StudioPageHeading title={t(identity.is_moderator ? 'instructorStudio.allCourses' : 'instructorStudio.courses')} description={t('studioVisual.coursesDescription')} />
    <StudioDataState resource={resource}>{data => <StudioCourseCollection courses={studioList(data)} />}</StudioDataState>
  </StudioEntrance>
}
export function CourseWorkspace() {
  const { id } = useParams()
  const { identity } = useOutletContext()
  const { t } = useTranslation()
  const resource = useStudioResource(`/studio/courses/${id}/`, { retainData: true })
  return <ResourceState resource={resource}>{course => <><div className="instructor-section-heading studio-course-context"><div><span className="instructor-badge">{t(`instructorStudio.${course.is_published ? 'published' : 'draft'}`)}</span><h2>{course.title}</h2></div><Button to={`/instructor/courses/${course.slug}/preview`} variant="secondary">{t('instructorStudio.preview')}</Button></div><nav className="instructor-tabs studio-course-tabs" aria-label={t('instructorStudio.courseNavigation')}>{['edit', 'curriculum', 'assessment', 'submissions', 'publication'].map(tab => <NavLink key={tab} to={`/instructor/courses/${id}/${tab}`}>{t(`instructorStudio.${tab}`)}</NavLink>)}</nav><Outlet context={{ course, reload: resource.reload, identity }} /></>}</ResourceState>
}
export function CourseForm({ initial, onSaved, onPrepared }) {
  const { t } = useTranslation()
  const metadata = useStudioResource('/studio/meta/')
  const { form, setForm, dirty, acceptSave } = useCourseMetadataDraft(initial)
  const protectedDraft = Boolean(!initial?.is_published && !onPrepared)
  const editableWhileSaving = Boolean(initial?.id && protectedDraft)
  const action = useStudioAction()
  // Pending writes can change the server even if the author reverts to the old baseline.
  useStudioDraftGuard(protectedDraft && (dirty || action.busy), 'instructorStudio.discardCourseChanges')
  const change = key => event => setForm(value => ({ ...value, [key]: event.target.value }))
  const options = (list, prefix) => (list || []).map(item => typeof item === 'string' ? { value: item, label: t(`instructorStudio.${prefix}.${item}`, { defaultValue: item }) } : Array.isArray(item) ? { value: item[0], label: t(`instructorStudio.${prefix}.${item[0]}`, { defaultValue: item[1] }) } : { value: item.value || item.id, label: prefix === 'directions' ? item.name : t(`instructorStudio.${prefix}.${item.value}`, { defaultValue: item.label || item.name }) })
  return <ResourceState resource={metadata}>{meta => <form className="instructor-form instructor-panel studio-metadata-editor" aria-busy={action.busy} onSubmit={event => { event.preventDefault(); if (initial?.is_published || action.busy) return; if (onPrepared) { onPrepared(form); return } const submitted = form; action.run(signal => initial?.id ? api.patch(`/studio/courses/${initial.id}/`, submitted, { signal }) : api.post('/studio/courses/', submitted, { signal }), response => { acceptSave(submitted, response); onSaved?.(response) }) }}><p>{t(initial?.is_published ? 'instructorStudio.publishedLocked' : 'instructorStudio.draftNotice')}</p>{protectedDraft && <SaveStatus busy={action.busy} dirty={dirty} error={action.error} saved={Boolean(action.message)} cleanKey="instructorStudio.courseSaved" dirtyKey="instructorStudio.courseUnsaved" />}<fieldset disabled={initial?.is_published || (action.busy && !editableWhileSaving)}><legend>{t('instructorStudio.edit')}</legend><Input label={t('instructorStudio.courseTitle')} value={form.title} onChange={change('title')} maxLength={255} required /><Input multiline label={t('instructorStudio.description')} value={form.description} onChange={change('description')} required /><div className="instructor-grid"><Select label={t('instructorStudio.direction')} value={form.direction} onChange={change('direction')} required options={[{ value: '', label: t('instructorStudio.choose') }, ...options(meta.directions, 'directions')]} /><Select label={t('instructorStudio.level')} value={form.level} onChange={change('level')} options={options(meta.levels || ['beginner', 'intermediate', 'advanced'], 'levels')} /><Select label={t('instructorStudio.enrollment')} value={form.enrollment_mode} onChange={change('enrollment_mode')} options={options(meta.enrollment_modes || ['approval', 'open'], 'enrollments')} /><Select label={t('instructorStudio.language')} value={form.language} onChange={change('language')} options={options(meta.languages || ['ru', 'kk', 'en'], 'languages')} /></div></fieldset><Notice error={action.error} message={protectedDraft ? undefined : action.message} /><Button type="submit" disabled={initial?.is_published || action.busy}>{t(action.busy ? 'instructorStudio.saving' : onPrepared ? 'instructorStudio.continueReview' : 'instructorStudio.save')}</Button></form>}</ResourceState>
}
export function NewCourse() {
  const navigate = useNavigate()
  const { t } = useTranslation()
  const [created, setCreated] = useState(null)
  // Navigate after the successful baseline/clean state has committed. Otherwise
  // the new-course guard would intercept its own successful creation redirect.
  useEffect(() => { if (created) navigate(`/instructor/courses/${created.id}/curriculum`) }, [created, navigate])
  return <><h2>{t('instructorStudio.newCourse')}</h2><CourseForm onSaved={setCreated} /></>
}
export function CourseSettings() {
  const { course, reload } = useOutletContext()
  return <CourseForm key={course.id} initial={course} onSaved={reload} />
}
