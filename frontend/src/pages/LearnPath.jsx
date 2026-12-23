import { Link, useNavigate, useParams } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { ArrowLeft } from 'lucide-react'
import api from '../api'
import Button from '../components/ui/Button'
import CurriculumReview from '../components/learning/CurriculumReview'
import { LearningError, LearningState, ModeNotice, RunProgress } from '../components/learning/LearningShared'
import PlanRequestForm from '../components/learning/PlanRequestForm'
import PlanUnits, { OpenUnit } from '../components/learning/PlanUnits'
import { useLearningAction, useLearningResource } from '../hooks/useLearning'
import { STUDENT_BASE } from '../utils/learning'

export function PlanFailure({ plan, course, onDone }) {
  const { t } = useTranslation()
  return <section className="arch-panel"><h2>{t('architect.failedTitle')}</h2>
    <p role="alert">{t(`architect.runErrors.${plan.error}`, { defaultValue: t('architect.runErrors.default') })} <code>{plan.error}</code></p>
    {plan.message && <blockquote>{plan.message}</blockquote>}
    <h3>{t('architect.refine')}</h3><PlanRequestForm course={course} plan={plan} onDone={onDone} /></section>
}

export default function LearnPath() {
  const { pathId } = useParams()
  const { t } = useTranslation()
  const navigate = useNavigate()
  const resource = useLearningResource(`${STUDENT_BASE}${pathId}/`)
  const action = useLearningAction()
  const changed = data => data?.units ? resource.replace(data) : resource.reload()
  async function archive() {
    if (!window.confirm(t('architect.archiveConfirm'))) return
    if (await action.run('archive', signal => api.post(`${STUDENT_BASE}${pathId}/archive/`, {}, { signal }))) navigate('/learn')
  }
  return <section className="arch-page"><Link className="arch-back" to="/learn"><ArrowLeft size={16} aria-hidden="true" />{t('architect.title')}</Link>
    <LearningState resource={resource}>{plan => {
      const generating = plan.units.find(unit => unit.run)
      return <><header className="arch-intro"><h1>{plan.title}</h1><p>{plan.revision?.content.description || plan.goal}</p>
        <p className="arch-muted">{t('architect.conditions', { minutes: plan.minutes, level: t(`levels.${plan.level}`) })}</p><ModeNotice capabilities={plan.capabilities} />
        {plan.status === 'active' && <div className="arch-progress"><progress max={100} value={plan.progress_percent} aria-label={t('architect.progressLabel', { title: plan.title })} /><span>{t('architect.lessonsDone', { done: plan.completed_units, total: plan.unit_count })}</span></div>}</header>
      {plan.run && plan.status === 'planning' && <RunProgress key={plan.run} runId={plan.run} title={t('architect.planning')} onSettled={resource.reload} />}
      {plan.status === 'failed' && <PlanFailure plan={plan} onDone={changed} />}
      {plan.proposal && <CurriculumReview key={plan.proposal.number} plan={plan} base={STUDENT_BASE} action={action} onChange={changed} />}
      {generating && <RunProgress key={generating.run} runId={generating.run} title={t('architect.preparing', { title: generating.outline.title })} onSettled={resource.reload} />}
      {plan.status === 'active' && <>{!plan.proposal && <LearningError error={action.error} />}
        <PlanUnits plan={plan} base={STUDENT_BASE} action={action} onChange={changed} open={unit => <OpenUnit unit={unit} to={`/learn/${plan.id}/units/${unit.key}`} />} /></>}
      <p className="arch-footer"><Button variant="ghost" disabled={Boolean(action.busy)} onClick={archive}>{t('architect.archive')}</Button></p></>
    }}</LearningState></section>
}
