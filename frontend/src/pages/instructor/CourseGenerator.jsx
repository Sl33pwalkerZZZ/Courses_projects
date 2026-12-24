import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { ArrowLeft, ArrowUpRight, Plus, Trash2 } from 'lucide-react'
import api from '../../api'
import Button from '../../components/ui/Button'
import CurriculumReview from '../../components/learning/CurriculumReview'
import LessonBlocks from '../../components/learning/LessonBlocks'
import { Field, LearningError, LearningState, ModeNotice, RunProgress, SourceList, Warnings } from '../../components/learning/LearningShared'
import PlanRequestForm from '../../components/learning/PlanRequestForm'
import PlanUnits from '../../components/learning/PlanUnits'
import { useLearningAction, useLearningResource } from '../../hooks/useLearning'
import { previewBlocks, STUDIO_BASE } from '../../utils/learning'
import { PlanFailure } from '../LearnPath'

export default function CourseGenerator() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const resource = useLearningResource(STUDIO_BASE)
  if (resource.error?.code === 'missing') return <section><h2>{t('architect.studio.title')}</h2><p role="status">{t('architect.unavailable')}</p></section>
  return <section className="arch-studio" aria-labelledby="generator-title"><h2 id="generator-title">{t('architect.studio.title')}</h2><p>{t('architect.studio.intro')}</p>
    <ModeNotice capabilities={resource.data?.capabilities} /><LearningError error={resource.error} onRetry={resource.reload} />
    {resource.data?.plans.length > 0 && <section aria-labelledby="drafts-title"><h3 id="drafts-title">{t('architect.studio.drafts')}</h3><ul className="arch-drafts">{resource.data.plans.map(plan => <li key={plan.id}><Link to={`/instructor/ai/${plan.id}`}>{plan.title}</Link>
      <small>{t(plan.imported_course ? 'architect.studio.imported' : `architect.planStatus.${plan.status}`)}{plan.unit_count > 0 && ` · ${t('architect.studio.ready', { done: plan.ready_units, total: plan.unit_count })}`}</small></li>)}</ul></section>}
    <section className="arch-panel" aria-labelledby="new-draft"><h3 id="new-draft">{t('architect.studio.create')}</h3><PlanRequestForm course onDone={plan => navigate(`/instructor/ai/${plan.id}`)} /></section></section>
}

export function CourseDraft() {
  const { draftId } = useParams()
  const { t } = useTranslation()
  const resource = useLearningResource(`${STUDIO_BASE}${draftId}/`)
  const action = useLearningAction()
  const [opened, setOpened] = useState(null)
  const changed = data => data?.units ? resource.replace(data) : resource.reload()
  return <section className="arch-studio"><Link className="arch-back" to="/instructor/ai"><ArrowLeft size={16} aria-hidden="true" />{t('architect.studio.title')}</Link>
    <LearningState resource={resource}>{plan => {
      const generating = plan.units.find(unit => unit.run)
      const locked = Boolean(plan.imported_course)
      return <><header><h2>{plan.title}</h2><p className="arch-muted">{t('architect.studio.conditions', { audience: plan.brief.audience, minutes: plan.minutes, count: plan.brief.lessons, level: t(`levels.${plan.level}`) })}</p><ModeNotice capabilities={plan.capabilities} /></header>
        {locked && <p className="v2-notice v2-notice--success">{t('architect.studio.importedText')} <Link to={`/instructor/courses/${plan.imported_course}/curriculum`}>{t('architect.studio.openCourse')}</Link></p>}
        {plan.run && plan.status === 'planning' && <RunProgress key={plan.run} runId={plan.run} title={t('architect.planning')} onSettled={resource.reload} />}
        {plan.status === 'failed' && <PlanFailure plan={plan} course onDone={changed} />}
        {plan.proposal && <CurriculumReview key={plan.proposal.number} course plan={plan} base={STUDIO_BASE} action={action} onChange={changed} />}
        {generating && <RunProgress key={generating.run} runId={generating.run} title={t('architect.preparing', { title: generating.outline.title })} onSettled={resource.reload} />}
        {plan.status === 'active' && <>{!plan.proposal && <LearningError error={action.error} />}
          <PlanUnits plan={plan} base={STUDIO_BASE} action={action} onChange={changed} regenerate locked={locked} open={unit => <Button aria-expanded={opened === unit.key} onClick={() => setOpened(opened === unit.key ? null : unit.key)}
            aria-label={t('architect.openUnit', { title: unit.outline.title })}>{t(opened === unit.key ? 'architect.studio.close' : 'architect.open')}</Button>} />
          {opened && <DraftLesson key={`${opened}:${plan.units.find(unit => unit.key === opened)?.version}`} base={`${STUDIO_BASE}${plan.id}/units/${opened}/`} locked={locked} onSaved={resource.reload} />}
          {!locked && <ImportPanel key={plan.units.map(unit => `${unit.version}${unit.status}`).join()} plan={plan} onImported={resource.reload} />}</>}</>
    }}</LearningState></section>
}

function DraftLesson({ base, locked, onSaved }) {
  const { t } = useTranslation()
  const resource = useLearningResource(base)
  const [editing, setEditing] = useState(false)
  return <section className="arch-panel arch-draft-lesson" aria-label={t('architect.studio.lesson')}><LearningState resource={resource}>{unit => !unit.content ? <p>{t('architect.notPrepared')}</p> : editing
    ? <LessonEditor unit={unit} base={base} onCancel={() => setEditing(false)} onSaved={() => { setEditing(false); onSaved() }} />
    : <><header className="arch-heading"><h3>{unit.content.title}</h3>{!locked && <Button variant="secondary" onClick={() => setEditing(true)}>{t('architect.studio.editLesson')}</Button>}</header>
      <p className="arch-muted">{t('architect.studio.previewText')}</p><Warnings items={unit.content.warnings} />
      <LessonBlocks blocks={previewBlocks(unit.content)} sources={unit.sources} media={unit.media} version={unit.version} />
      <AnswerKeys content={unit.content} verification={unit.verification} /><SourceList sources={unit.sources} /></>}</LearningState></section>
}

function AnswerKeys({ content, verification }) {
  const { t } = useTranslation()
  const rows = content.blocks.map((block, index) => ({ ...block, check: verification[`b${String(index + 1).padStart(2, '0')}`] })).filter(block => block.type === 'quiz')
  return <details className="arch-keys"><summary>{t('architect.studio.keys')}</summary><ol>{rows.map((block, index) => <li key={index}><p>{block.text}</p>
    <p><strong>{(block.answers || block.choices.filter(choice => choice.correct).map(choice => choice.text)).join(' / ')}</strong> — {block.explanation}</p>
    <p className="arch-muted">{t(`architect.studio.check.${block.check}`)}{block.evidence && `: «${block.evidence}»`}</p></li>)}</ol></details>
}

function LessonEditor({ unit, base, onCancel, onSaved }) {
  const { t } = useTranslation()
  const action = useLearningAction()
  const [form, setForm] = useState(() => ({ ...unit.content, blocks: unit.content.blocks.map(block => ({ ...block, id: crypto.randomUUID() })) }))
  const blocks = update => setForm(previous => ({ ...previous, blocks: update(previous.blocks) }))
  const patch = (id, change) => blocks(rows => rows.map(row => row.id === id ? { ...row, ...change } : row))
  async function save(event) {
    event.preventDefault()
    const content = { ...form, blocks: form.blocks.map(block => Object.fromEntries(Object.entries(block).filter(([key]) => key !== 'id'))) }
    if (await action.run('save', signal => api.put(base, { version: unit.version, content }, { signal }))) onSaved()
  }
  return <form className="arch-form arch-editor" onSubmit={save} aria-busy={Boolean(action.busy)}><h3>{t('architect.studio.editLesson')}</h3>
    <Field label={t('architect.field.title')} value={form.title} required minLength={3} maxLength={160} onChange={event => setForm(previous => ({ ...previous, title: event.target.value }))} />
    {form.blocks.map((block, index) => <fieldset key={block.id}><legend>{index + 1}. {t(`architect.block.${block.type}`)}</legend>
      <Field label={t('architect.field.blockTitle')} value={block.title} maxLength={160} onChange={event => patch(block.id, { title: event.target.value })} />
      <Field multiline rows={block.type === 'explanation' ? 7 : 3} label={t(block.type === 'quiz' ? 'architect.field.question' : 'architect.field.text')} value={block.text} maxLength={4000} onChange={event => patch(block.id, { text: event.target.value })} />
      {block.type === 'code_example' && <Field multiline rows={6} className="arch-code-input" label={t('architect.code')} value={block.code} maxLength={4000} onChange={event => patch(block.id, { code: event.target.value })} />}
      {block.steps && <Field multiline rows={5} label={t('architect.steps')} hint={t('architect.field.linesHint')} value={block.steps.join('\n')} onChange={event => patch(block.id, { steps: event.target.value.split('\n') })} />}
      {block.choices?.map((choice, position) => <div key={position} className="arch-choice-edit"><input type={block.question_type === 'single' ? 'radio' : 'checkbox'} name={`key-${block.id}`} checked={choice.correct} aria-label={t('architect.field.correct', { number: position + 1 })}
        onChange={event => patch(block.id, { choices: block.choices.map((item, i) => ({ ...item, correct: i === position ? event.target.checked : block.question_type === 'single' ? false : item.correct })) })} />
        <input value={choice.text} required maxLength={400} aria-label={t('architect.field.choice', { number: position + 1 })} onChange={event => patch(block.id, { choices: block.choices.map((item, i) => i === position ? { ...item, text: event.target.value } : item) })} />
        <Button variant="ghost" className="v2-icon-button" disabled={block.choices.length <= 2} aria-label={t('architect.field.removeChoice', { number: position + 1 })} onClick={() => patch(block.id, { choices: block.choices.filter((_, i) => i !== position) })}><Trash2 size={16} aria-hidden="true" /></Button></div>)}
      {block.choices && <Button variant="ghost" disabled={block.choices.length >= 6} onClick={() => patch(block.id, { choices: [...block.choices, { text: '', correct: false }] })}><Plus size={16} aria-hidden="true" />{t('architect.field.addChoice')}</Button>}
      {block.answers && <Field multiline label={t('architect.field.answers')} hint={t('architect.field.linesHint')} value={block.answers.join('\n')} onChange={event => patch(block.id, { answers: event.target.value.split('\n') })} />}
      {block.type === 'quiz' && <Field multiline label={t('architect.field.explanation')} value={block.explanation} required maxLength={1200} onChange={event => patch(block.id, { explanation: event.target.value })} />}
      <Button variant="ghost" onClick={() => blocks(rows => rows.filter(row => row.id !== block.id))}><Trash2 size={16} aria-hidden="true" />{t('architect.field.removeBlock')}</Button></fieldset>)}
    <LearningError error={action.error} />
    <div className="arch-actions"><Button type="submit" disabled={Boolean(action.busy)}>{t(action.busy ? 'architect.saving' : 'architect.saveVersion')}</Button><Button variant="ghost" onClick={onCancel}>{t('architect.cancelEdit')}</Button></div></form>
}

function ImportPanel({ plan, onImported }) {
  const { t } = useTranslation()
  const review = useLearningResource(`${STUDIO_BASE}${plan.id}/import/`)
  const metadata = useLearningResource('/studio/meta/')
  const action = useLearningAction()
  const [form, setForm] = useState({ direction: '', enrollment_mode: 'approval', confirm: false })
  async function submit(event) {
    event.preventDefault()
    if (await action.run('import', signal => api.post(`${STUDIO_BASE}${plan.id}/import/`, { ...form, direction: Number(form.direction), content_hash: review.data.content_hash }, { signal }))) onImported()
  }
  return <section className="arch-panel" aria-labelledby="import-title"><h3 id="import-title">{t('architect.studio.importTitle')}</h3><p>{t('architect.studio.importText')}</p>
    <LearningState resource={review}>{data => data.ready ? <form className="arch-form" onSubmit={submit} aria-busy={Boolean(action.busy)}>
      <ul className="arch-import-report">{data.units.map(unit => <li key={unit.key}><strong>{unit.title}</strong><small>{t('architect.studio.counts', { questions: unit.questions, assignments: unit.assignments })}</small>
        {unit.notes.length > 0 && <ul>{unit.notes.map(note => <li key={note}>{t(`architect.studio.notes.${note}`)}</li>)}</ul>}</li>)}</ul>
      <LearningState resource={metadata}>{meta => <div className="arch-form-row"><Field label={t('instructorStudio.direction')} required value={form.direction} onChange={event => setForm(previous => ({ ...previous, direction: event.target.value }))}
        options={[['', t('instructorStudio.choose')], ...meta.directions.map(item => [item.id ?? item.value, item.name ?? item.label])]} />
        <Field label={t('instructorStudio.enrollment')} value={form.enrollment_mode} onChange={event => setForm(previous => ({ ...previous, enrollment_mode: event.target.value }))} options={['approval', 'open'].map(value => [value, t(`instructorStudio.enrollments.${value}`)])} /></div>}</LearningState>
      <label className="arch-choice"><input type="checkbox" required checked={form.confirm} onChange={event => setForm(previous => ({ ...previous, confirm: event.target.checked }))} /><span>{t('architect.studio.confirmImport', { count: data.units.length })}</span></label>
      <LearningError error={action.error} onRetry={action.error?.code === 'draft_changed' ? review.reload : null} />
      <Button type="submit" disabled={Boolean(action.busy) || !form.confirm || !form.direction}>{t(action.busy ? 'architect.studio.importing' : 'architect.studio.import')}<ArrowUpRight size={16} aria-hidden="true" /></Button></form>
      : <p>{t('architect.studio.missing', { count: data.missing.length })}</p>}</LearningState></section>
}
