import { Link, useLocation, useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { ArrowUpRight } from 'lucide-react'
import Button from '../components/ui/Button'
import { LearningError, ModeNotice } from '../components/learning/LearningShared'
import PlanRequestForm from '../components/learning/PlanRequestForm'
import { useLearningResource } from '../hooks/useLearning'
import { STUDENT_BASE } from '../utils/learning'

export function PathCard({ plan }) {
  const { t } = useTranslation()
  const next = plan.next_unit
  return <article className="arch-card"><h3><Link to={`/learn/${plan.id}`}>{plan.title}</Link></h3>
    <p className="arch-muted">{t(`architect.planStatus.${plan.status}`)}{plan.unit_count > 0 && ` · ${t('architect.lessonsDone', { done: plan.completed_units, total: plan.unit_count })}`}</p>
    {plan.status === 'active' && <progress max={100} value={plan.progress_percent} aria-label={t('architect.progressLabel', { title: plan.title })} />}
    <Button variant="secondary" to={next?.ready ? `/learn/${plan.id}/units/${next.key}` : `/learn/${plan.id}`} aria-label={`${t('architect.continue')}: ${plan.title}`}>
      {t(plan.status === 'active' ? 'architect.continue' : 'architect.open')}<ArrowUpRight size={16} aria-hidden="true" /></Button></article>
}

export default function Learn() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const { state } = useLocation()
  const resource = useLearningResource(STUDENT_BASE)
  if (resource.error?.code === 'missing') return <section className="arch-page"><h1>{t('architect.title')}</h1><p role="status">{t('architect.unavailable')}</p><Button to="/">{t('header.catalog')}</Button></section>
  const plans = resource.data?.plans
  return <section className="arch-page" aria-labelledby="learn-title"><header className="arch-intro"><h1 id="learn-title">{t('architect.title')}</h1><p>{t('architect.intro')}</p><ModeNotice capabilities={resource.data?.capabilities} /></header>
    {resource.loading && <p role="status">{t('common.loading')}</p>}
    <LearningError error={resource.error} onRetry={resource.reload} />
    {plans?.length > 0 && <section aria-labelledby="my-paths"><h2 id="my-paths">{t('architect.myPaths')}</h2><div className="arch-cards">{plans.map(plan => <PathCard key={plan.id} plan={plan} />)}</div></section>}
    {plans && <section aria-labelledby="new-path" className="arch-panel"><h2 id="new-path">{t('architect.newPath')}</h2><PlanRequestForm goal={state?.goal || ''} onDone={plan => navigate(`/learn/${plan.id}`)} /></section>}
    {plans && <p className="arch-footer"><Link to="/agents">{t('architect.journal')}</Link></p>}
  </section>
}
