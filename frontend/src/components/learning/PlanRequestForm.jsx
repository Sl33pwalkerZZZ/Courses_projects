import { useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Sparkles } from 'lucide-react'
import api from '../../api'
import Button from '../ui/Button'
import { useLearningAction } from '../../hooks/useLearning'
import { createIntent, STUDENT_BASE, STUDIO_BASE } from '../../utils/learning'
import { Field, LearningError } from './LearningShared'

const KINDS = ['curated', 'lesson', 'web']

// One form for a new request and for a repeated research with changed conditions.
export default function PlanRequestForm({ course = false, plan, goal = '', onDone }) {
  const { t, i18n } = useTranslation()
  const action = useLearningAction()
  const intent = useRef(null)
  const [form, setForm] = useState(() => ({
    goal: plan?.goal || goal, minutes: plan?.minutes || (course ? 45 : 30), level: plan?.level || 'beginner',
    language: plan?.language || i18n.resolvedLanguage || 'ru', notes: plan?.brief.notes || '', sources: plan?.brief.sources || KINDS,
    ...(course ? { audience: plan?.brief.audience || '', objectives: plan?.brief.objectives || '', lessons: plan?.brief.lessons || 10 } : {}),
  }))
  const change = name => event => setForm(previous => ({ ...previous, [name]: event.target.value }))
  const base = course ? STUDIO_BASE : STUDENT_BASE
  async function submit(event) {
    event.preventDefault()
    if (!form.sources.length) return
    const body = { ...form, minutes: Number(form.minutes), ...(course ? { lessons: Number(form.lessons) } : {}) }
    intent.current ??= createIntent()
    const data = await action.run('request', signal => api.post(plan ? `${base}${plan.id}/research/` : base,
      { ...body, idempotency_key: intent.current.key(body) }, { signal }))
    if (data) { intent.current.done(); onDone(data) }
  }
  return <form className="arch-form" onSubmit={submit} aria-busy={Boolean(action.busy)}>
    <Field multiline label={t(course ? 'architect.form.courseGoal' : 'architect.form.goal')} value={form.goal} onChange={change('goal')}
      required minLength={3} maxLength={500} placeholder={t(course ? 'architect.form.courseExample' : 'architect.form.example')} />
    {course && <Field label={t('architect.form.audience')} value={form.audience} onChange={change('audience')} required maxLength={300} />}
    <div className="arch-form-row">
      <Field label={t(course ? 'architect.form.lessonMinutes' : 'architect.form.minutes')} type="number" min={5} max={480} required value={form.minutes} onChange={change('minutes')} />
      {course && <Field label={t('architect.form.lessons')} type="number" min={1} max={20} required value={form.lessons} onChange={change('lessons')} />}
      <Field label={t('architect.form.level')} value={form.level} onChange={change('level')} options={['beginner', 'intermediate', 'advanced'].map(value => [value, t(`levels.${value}`)])} />
      <Field label={t('architect.form.language')} value={form.language} onChange={change('language')} options={[['ru', 'Русский'], ['kk', 'Қазақша'], ['en', 'English']]} />
    </div>
    {course && <Field multiline label={t('architect.form.objectives')} value={form.objectives} onChange={change('objectives')} maxLength={1000} />}
    <Field multiline label={t('architect.form.notes')} hint={t('architect.form.notesHint')} value={form.notes} onChange={change('notes')} maxLength={500} />
    <fieldset className="arch-checks"><legend>{t('architect.form.sources')}</legend>{KINDS.map(kind => <label key={kind}><input type="checkbox" checked={form.sources.includes(kind)}
      onChange={event => setForm(previous => ({ ...previous, sources: KINDS.filter(item => item === kind ? event.target.checked : previous.sources.includes(item)) }))} />{t(`architect.form.source.${kind}`)}</label>)}
      {!form.sources.length && <p role="alert" className="error">{t('architect.form.sourceRequired')}</p>}</fieldset>
    <LearningError error={action.error} />
    <Button type="submit" disabled={Boolean(action.busy) || !form.sources.length}><Sparkles size={18} aria-hidden="true" />{t(action.busy ? 'architect.form.sending' : plan ? 'architect.form.again' : course ? 'architect.form.createCourse' : 'architect.form.create')}</Button>
  </form>
}
