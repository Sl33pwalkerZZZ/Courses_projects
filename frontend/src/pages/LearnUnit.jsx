import { useEffect, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { ArrowLeft, ArrowRight, CircleCheck } from 'lucide-react'
import api from '../api'
import Button from '../components/ui/Button'
import LessonBlocks from '../components/learning/LessonBlocks'
import { LearningError, LearningState, RunProgress, SourceList, Warnings } from '../components/learning/LearningShared'
import { UnitStatus } from '../components/learning/PlanUnits'
import TutorPanel from '../components/learning/TutorPanel'
import { useLearningAction, useLearningResource } from '../hooks/useLearning'
import { newKey, STUDENT_BASE } from '../utils/learning'

export default function LearnUnit() {
  const { pathId, unitKey } = useParams()
  return <UnitWorkspace key={`${pathId}/${unitKey}`} pathId={pathId} unitKey={unitKey} />
}

function UnitWorkspace({ pathId, unitKey }) {
  const { t } = useTranslation()
  const base = `${STUDENT_BASE}${pathId}/units/${unitKey}/`
  const resource = useLearningResource(base)
  const action = useLearningAction()
  return <section className="arch-page arch-page--unit"><Link className="arch-back" to={`/learn/${pathId}`}><ArrowLeft size={16} aria-hidden="true" />{resource.data?.plan.title || t('architect.title')}</Link>
    <LearningState resource={resource}>{unit => <div className="arch-workspace">
      <nav className="arch-outline-nav" aria-label={t('architect.lessons')}><details open><summary>{t('architect.lessons')}</summary><ol>{unit.units.map(item => <li key={item.key}>
        {item.version ? <Link to={`/learn/${pathId}/units/${item.key}`} aria-current={item.key === unitKey ? 'page' : undefined}>{item.outline.title}</Link> : <span>{item.outline.title}</span>}<UnitStatus unit={item} /></li>)}</ol></details></nav>
      <article className="arch-lesson"><header><h1>{unit.outline.title}</h1><UnitStatus unit={unit} />
        <ul className="arch-objectives">{(unit.content?.objectives || unit.outline.objectives).map(item => <li key={item}>{item}</li>)}</ul></header>
      {unit.run && <RunProgress key={unit.run} runId={unit.run} title={t('architect.preparing', { title: unit.outline.title })} onSettled={resource.reload} />}
      {!unit.content && !unit.run && <div className="arch-panel"><p>{t('architect.notPrepared')}</p>{unit.error && <p role="alert">{t(`architect.runErrors.${unit.error}`, { defaultValue: t('architect.runErrors.default') })}</p>}
        <LearningError error={action.error} />
        <Button disabled={Boolean(action.busy)} onClick={() => action.run('prepare', signal => api.post(`${base}prepare/`, { idempotency_key: newKey() }, { signal })).then(data => data && resource.reload())}>{t('architect.prepare')}</Button></div>}
      {unit.content && <LessonContent key={unit.version} unit={unit} base={base} pathId={pathId} reload={resource.reload} replace={resource.replace} />}
      </article></div>}</LearningState></section>
}

function LessonContent({ unit, base, pathId, reload, replace }) {
  const { t } = useTranslation()
  const tutor = useLearningAction()
  const finish = useLearningAction()
  const [attempts, setAttempts] = useState(unit.session.attempts)
  const [progress, setProgress] = useState({ done: unit.done, required: unit.required, done_blocks: unit.session.done_blocks })
  const [run, setRun] = useState(null)
  const [failure, setFailure] = useState('')
  const root = useRef(null)
  const saved = useRef(unit.session.position)
  const planUrl = `${STUDENT_BASE}${pathId}/`
  const { blocks } = unit.content
  const resume = !unit.completed && unit.session.position > 0 ? blocks[unit.session.position] : null

  // Remember the deepest visible block, at most one request per pause.
  useEffect(() => {
    let timer
    const observer = new IntersectionObserver(entries => {
      const seen = Math.max(-1, ...entries.filter(entry => entry.isIntersecting).map(entry => blocks.findIndex(block => block.id === entry.target.dataset.block)))
      if (seen <= saved.current) return
      saved.current = seen
      clearTimeout(timer)
      timer = setTimeout(() => { api.post(`${base}position/`, { position: saved.current }).catch(() => {}) }, 1500)
    }, { threshold: .5 })
    root.current?.querySelectorAll('[data-block]').forEach(element => observer.observe(element))
    return () => { observer.disconnect(); clearTimeout(timer) }
  }, [base, blocks])

  function answered(result) {
    if (!result.suggestion) setAttempts(previous => ({ ...previous, [result.block_id]: result }))
    setProgress(result.progress)
    if (result.tutor_run) setRun(result.tutor_run)
  }
  async function ask(body, key) {
    const data = await tutor.run('ask', signal => api.post(`${base}tutor/`, { ...body, idempotency_key: key }, { signal }))
    if (data) { setFailure(''); setRun(data.id) }
    return Boolean(data)
  }
  async function help(attempt) {
    if (await ask({ attempt }, newKey())) document.getElementById('tutor-title')?.scrollIntoView({ block: 'start' })
  }
  const complete = () => finish.run('complete', signal => api.post(`${base}complete/`, {}, { signal })).then(data => data && replace(data))
  const offered = Object.values(attempts).find(item => item.offer_tutor && item.is_correct === false)
  const index = unit.units.findIndex(item => item.key === unit.key)
  const next = unit.units[index + 1]
  return <><Warnings items={unit.content.warnings} />
    {resume && <p><a href={`#block-${resume.id}`}>{t('architect.resume')}</a></p>}
    <div ref={root}><LessonBlocks blocks={blocks} sources={unit.sources} attempts={attempts} submitUrl={`${base}attempts/`} version={unit.version} onResult={answered}
      onHelp={help} helpBusy={Boolean(run) || Boolean(tutor.busy)} /></div>
    <SourceList sources={unit.sources} />
    {offered && unit.plan.tutor_mode === 'suggest' && !run && <div className="v2-notice v2-notice--info" role="status"><p>{t('architect.tutor.offer')}</p><Button variant="secondary" disabled={Boolean(tutor.busy)} onClick={() => help(offered.id)}>{t('architect.askHelp')}</Button></div>}
    <section className="arch-complete" aria-live="polite">{unit.completed ? <p className="v2-notice v2-notice--success"><CircleCheck size={18} aria-hidden="true" /> {t('architect.unitCompleted')}</p>
      : <><p>{t('architect.tasksDone', { done: progress.done, total: progress.required })}</p><LearningError error={finish.error} />
        <Button disabled={Boolean(finish.busy) || progress.done < progress.required} onClick={complete}>{t('architect.complete')}</Button></>}
    {unit.completed && next && <Button to={next.version ? `/learn/${pathId}/units/${next.key}` : `/learn/${pathId}`}>{t(next.version ? 'architect.nextLesson' : 'architect.prepareNext', { title: next.outline.title })}<ArrowRight size={16} aria-hidden="true" /></Button>}</section>
    <TutorPanel planUrl={planUrl} mode={unit.plan.tutor_mode} suggestions={unit.session.suggestions} run={run} submitUrl={`${base}attempts/`} version={unit.version} action={tutor}
      onAsk={ask} onResult={answered} failure={failure} onSettled={row => { setRun(null); setFailure(row.error); reload() }} onMode={mode => replace({ ...unit, plan: { ...unit.plan, tutor_mode: mode } })} /></>
}
