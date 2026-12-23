import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { ArrowDown, ArrowUp, Check, Pencil, Plus, Trash2 } from 'lucide-react'
import api from '../../api'
import Button from '../ui/Button'
import { curriculumForm, curriculumSubmission } from '../../utils/learning'
import { Field, LearningError, SourceList, Warnings } from './LearningShared'
import PlanRequestForm from './PlanRequestForm'

const PRACTICE = ['quiz', 'exercise', 'project']

// Review, edit and exact confirmation of one curriculum revision (personal path or course draft).
export default function CurriculumReview({ plan, base, action, onChange, course = false }) {
  const { t } = useTranslation()
  const [mode, setMode] = useState('review')
  const { proposal } = plan
  const { content } = proposal
  const existing = new Set(plan.units.map(unit => unit.key))
  const change = plan.status === 'active'
  const exact = { number: proposal.number, content_hash: proposal.content_hash }
  const send = (name, tail) => action.run(name, signal => api.post(`${base}${plan.id}/${tail}/`, exact, { signal })).then(data => data && onChange(data))
  if (mode === 'edit') return <CurriculumEditor plan={plan} base={base} action={action} onCancel={() => setMode('review')} onSaved={data => { setMode('review'); onChange(data) }} />
  const modules = content.units.reduce((groups, unit) => {
    if (groups.at(-1)?.name !== unit.module) groups.push({ name: unit.module, units: [] })
    groups.at(-1).units.push(unit)
    return groups
  }, [])
  return <section className="arch-review" aria-labelledby="curriculum-title">
    <header><p className="arch-muted">{t('architect.version', { number: proposal.number })} · {t(`architect.origin.${proposal.origin}`)}</p>
      <h2 id="curriculum-title">{t(change ? 'architect.changeTitle' : 'architect.proposal')}</h2>
      <p>{change ? proposal.reason || t('architect.changeText') : content.description}</p></header>
    {proposal.catalog.length > 0 && !change && <section className="arch-catalog"><h3>{t(course ? 'architect.similarCourses' : 'architect.readyCourses')}</h3>
      <p>{t(course ? 'architect.similarText' : 'architect.readyText')}</p>
      <ul>{proposal.catalog.map(item => <li key={item.id}><Link to={`/courses/${encodeURIComponent(item.slug)}`}>{item.title}</Link> <small>{t(`levels.${item.level}`, { defaultValue: item.level })}</small></li>)}</ul></section>}
    {!change && <section><h3>{t('architect.objectives')}</h3><ul>{content.objectives.map(item => <li key={item}>{item}</li>)}</ul></section>}
    <section><h3>{t('architect.programme', { count: content.units.length })}</h3>
      {modules.map((group, index) => <div key={index} className="arch-module">{group.name && <h4>{group.name}</h4>}
        <ol className="arch-outline">{group.units.map(unit => <li key={unit.key} value={content.units.indexOf(unit) + 1} data-new={change && !existing.has(unit.key) ? '' : undefined}>
          <details><summary><strong>{unit.title}</strong><small>{t('architect.minutes', { count: unit.minutes })} · {t(`architect.practice.${unit.practice}`)}{change && !existing.has(unit.key) && ` · ${t('architect.newUnit')}`}</small></summary>
            <p>{unit.summary}</p><ul>{unit.objectives.map(item => <li key={item}>{item}</li>)}</ul>
            {unit.source_ids.length > 0 && <p className="arch-muted">{t('architect.sources')}: {unit.source_ids.map(id => proposal.sources.find(source => source.id === id)?.title || id).join(', ')}</p>}</details></li>)}</ol></div>)}</section>
    <SourceList sources={proposal.sources} />
    <Warnings items={content.warnings} />
    {content.questions.length > 0 && !change && <section className="v2-notice v2-notice--info"><h3>{t('architect.questions')}</h3><ul>{content.questions.map(item => <li key={item}>{item}</li>)}</ul>
      <p>{t('architect.questionsText')}</p></section>}
    <LearningError error={action.error} />
    <p className="arch-muted">{t(change ? 'architect.confirmChangeText' : course ? 'architect.confirmCourseText' : 'architect.confirmText', { number: proposal.number })}</p>
    <div className="arch-actions">
      <Button disabled={Boolean(action.busy)} onClick={() => send('confirm', 'confirm')}><Check size={18} aria-hidden="true" />{t(action.busy === 'confirm' ? 'architect.confirming' : change ? 'architect.confirmChange' : 'architect.confirm')}</Button>
      {change ? <Button variant="secondary" disabled={Boolean(action.busy)} onClick={() => send('decline', 'decline')}>{t('architect.decline')}</Button> : <>
        <Button variant="secondary" disabled={Boolean(action.busy)} onClick={() => setMode('edit')}><Pencil size={16} aria-hidden="true" />{t('architect.edit')}</Button>
        <Button variant="ghost" aria-expanded={mode === 'refine'} disabled={Boolean(action.busy)} onClick={() => setMode(mode === 'refine' ? 'review' : 'refine')}>{t('architect.refine')}</Button></>}
    </div>
    {mode === 'refine' && <PlanRequestForm course={course} plan={plan} onDone={onChange} />}
  </section>
}

function CurriculumEditor({ plan, base, action, onCancel, onSaved }) {
  const { t } = useTranslation()
  const { proposal } = plan
  const [form, setForm] = useState(() => curriculumForm(proposal.content))
  const change = name => event => setForm(previous => ({ ...previous, [name]: event.target.value }))
  const units = update => setForm(previous => ({ ...previous, units: update(previous.units) }))
  const changeUnit = (id, name) => event => units(rows => rows.map(row => row.id === id ? { ...row, [name]: event.target.value } : row))
  const move = (index, step) => units(rows => { const next = [...rows]; [next[index], next[index + step]] = [next[index + step], next[index]]; return next })
  async function save(event) {
    event.preventDefault()
    const data = await action.run('edit', signal => api.post(`${base}${plan.id}/revisions/`, { base_number: proposal.number, ...curriculumSubmission(form) }, { signal }))
    if (data) onSaved(data)
  }
  return <form className="arch-form arch-editor" onSubmit={save} aria-busy={Boolean(action.busy)}><h2>{t('architect.edit')}</h2>
    <Field label={t('architect.field.title')} value={form.title} onChange={change('title')} required minLength={3} maxLength={200} />
    <Field multiline label={t('architect.field.description')} value={form.description} onChange={change('description')} required minLength={30} maxLength={2000} />
    <Field multiline label={t('architect.field.objectives')} hint={t('architect.field.linesHint')} value={form.objectives} onChange={change('objectives')} required />
    <ol className="arch-edit-units">{form.units.map((unit, index) => <li key={unit.id}><fieldset><legend>{t('architect.unitNumber', { number: index + 1 })}</legend>
      <Field label={t('architect.field.title')} value={unit.title} onChange={changeUnit(unit.id, 'title')} required minLength={3} maxLength={160} />
      <Field multiline label={t('architect.field.summary')} value={unit.summary} onChange={changeUnit(unit.id, 'summary')} required minLength={20} maxLength={600} />
      <Field multiline label={t('architect.field.objectives')} hint={t('architect.field.linesHint')} value={unit.objectives} onChange={changeUnit(unit.id, 'objectives')} required />
      <div className="arch-form-row"><Field label={t('architect.field.minutes')} type="number" min={5} max={180} required value={unit.minutes} onChange={changeUnit(unit.id, 'minutes')} />
        <Field label={t('architect.field.practice')} value={unit.practice} onChange={changeUnit(unit.id, 'practice')} options={PRACTICE.map(value => [value, t(`architect.practice.${value}`)])} />
        <Field label={t('architect.field.module')} value={unit.module} onChange={changeUnit(unit.id, 'module')} maxLength={160} /></div>
      <div className="arch-actions"><Button variant="secondary" className="v2-icon-button" aria-label={t('architect.moveUp', { title: unit.title })} disabled={index === 0} onClick={() => move(index, -1)}><ArrowUp size={18} aria-hidden="true" /></Button>
        <Button variant="secondary" className="v2-icon-button" aria-label={t('architect.moveDown', { title: unit.title })} disabled={index === form.units.length - 1} onClick={() => move(index, 1)}><ArrowDown size={18} aria-hidden="true" /></Button>
        <Button variant="ghost" aria-label={t('architect.removeUnit', { title: unit.title })} disabled={form.units.length === 1} onClick={() => units(rows => rows.filter(row => row.id !== unit.id))}><Trash2 size={16} aria-hidden="true" />{t('architect.remove')}</Button></div>
    </fieldset></li>)}</ol>
    <Button variant="secondary" disabled={form.units.length >= 20} onClick={() => units(rows => [...rows, { id: crypto.randomUUID(), title: '', summary: '', objectives: '', minutes: 30, practice: 'exercise', module: rows.at(-1)?.module || '', source_ids: [] }])}><Plus size={16} aria-hidden="true" />{t('architect.addUnit')}</Button>
    <LearningError error={action.error} />
    <div className="arch-actions"><Button type="submit" disabled={Boolean(action.busy)}>{t(action.busy === 'edit' ? 'architect.saving' : 'architect.saveVersion')}</Button>
      <Button variant="ghost" onClick={onCancel}>{t('architect.cancelEdit')}</Button></div>
  </form>
}
