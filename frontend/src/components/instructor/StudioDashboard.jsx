import { motion } from 'motion/react'
import { Link } from 'react-router-dom'
import { ArrowUpRight, Plus, FileUp, Library, ClipboardCheck, Sparkles } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { useLearningStatus } from '../../hooks/useLearning'
import { useReducedMotion } from '../../hooks/useMotionPreferences'
import Button from '../ui/Button'
import StudioCourseCollection from './StudioCourseCollection'
import './studio-dashboard.css'
import { studioList } from '../../utils/instructorStudio'

export function StudioDataState({ resource, children }) {
  const { t } = useTranslation()
  if (resource.loading) return <div className="studio-resource-state" aria-busy="true"><p role="status">{t('common.loading')}</p><div className="studio-resource-skeleton" aria-hidden="true"><i /><i /><i /></div></div>
  if (resource.error) return <div className="studio-resource-state" role="alert"><h3>{t('instructorStudio.loadError')}</h3><p>{resource.error}</p><Button onClick={resource.reload} variant="secondary">{t('common.retry')}</Button></div>
  return children(resource.data)
}

export function StudioEntrance({ children, className = '' }) {
  const reduced = useReducedMotion()
  return <motion.div className={`studio-view ${className}`.trim()} initial={reduced ? false : { y: 12 }} animate={{ y: 0 }} transition={{ duration: reduced ? 0 : .45, ease: [.2,.8,.2,1] }}>{children}</motion.div>
}

export function StudioPageHeading({ title, description }) {
  const { t } = useTranslation()
  const generator = useLearningStatus() === 'available'
  return <header className="studio-page-heading"><div><p className="studio-overline">{t('studioVisual.workspace')}</p><h2>{title}</h2><p>{description}</p></div>
    <div className="studio-action-group"><Button to="/instructor/courses/new"><Plus size={18} aria-hidden="true" />{t('instructorStudio.newCourse')}</Button>
      {generator && <Button to="/instructor/ai" variant="secondary"><Sparkles size={18} aria-hidden="true" />{t('architect.studio.create')}</Button>}
      <Button to="/instructor/import" variant="secondary"><FileUp size={18} aria-hidden="true" />{t('instructorStudio.import')}</Button></div></header>
}

export function StudioAttention({ counts, moderator }) {
  const { t, i18n } = useTranslation()
  const valid = key => Number.isInteger(counts[key]) && counts[key] >= 0
  const queues = [
    { key: 'pending_submissions', to: '/instructor/submissions', action: 'reviewWork' },
    { key: 'pending_publications', to: moderator ? '/instructor/reviews' : null, action: 'reviewCourses' },
  ].filter(item => valid(item.key))
  return <section className="studio-attention" aria-label={t('studioDashboard.attention')}>
    <h3>{t('studioDashboard.attention')}</h3>
    {!queues.length && <p>{t('studioDashboard.countsUnavailable')}</p>}
    <dl>{queues.map(item => <div key={item.key}>
      <dt>{t(`instructorStudio.metrics.${item.key}`)}</dt>
      <dd>{new Intl.NumberFormat(i18n.resolvedLanguage).format(counts[item.key])}</dd>
      {counts[item.key] > 0 && (item.to
        ? <dd className="studio-queue-action"><Link to={item.to}>{t(`studioDashboard.${item.action}`)}<ArrowUpRight size={16} aria-hidden="true" /></Link></dd>
        : <dd className="studio-queue-action">{t('studioDashboard.awaitingModerator')}</dd>)}
    </div>)}</dl>
    {queues.length === 2 && queues.every(item => counts[item.key] === 0) && <p>{t('studioDashboard.noPending')}</p>}
  </section>
}

export default function StudioDashboard({ metrics, projects, moderator = false }) {
  const { t, i18n } = useTranslation()
  const keys = ['courses','published','drafts']
  return <StudioEntrance className="studio-dashboard"><StudioPageHeading title={t('instructorStudio.dashboard')} description={t('studioVisual.dashboardDescription')} />
    <StudioDataState resource={metrics}>{data => {
      const counts = data?.counts || data || {}
      return <><StudioAttention counts={counts} moderator={moderator} />
        <section className="studio-course-summary" aria-label={t('studioDashboard.summary')}><h3>{t('studioDashboard.summary')}</h3><dl className="studio-metric-strip studio-course-counts">{keys.filter(key => Number.isInteger(counts[key]) && counts[key] >= 0).map(key => <div key={key}>
          <dt>{t(`instructorStudio.metrics.${key}`)}</dt><dd>{new Intl.NumberFormat(i18n.resolvedLanguage).format(counts[key])}</dd></div>)}</dl></section></>
    }}</StudioDataState>
    <div className="studio-workbench-heading"><h3>{t(moderator ? 'instructorStudio.allCourses' : 'instructorStudio.courses')}</h3>
      <Link to="/instructor/courses">{t('studioVisual.viewAll')}<ArrowUpRight size={18} aria-hidden="true" /></Link></div>
    <StudioDataState resource={projects}>{data => <StudioCourseCollection courses={studioList(data).slice(0,4)} compact />}</StudioDataState>
    <nav className="studio-dashboard-links" aria-label={t('studioVisual.quickActions')}>
      <Link to="/instructor/submissions"><ClipboardCheck size={18} aria-hidden="true" />{t('instructorStudio.submissions')}</Link>
      <Link to="/instructor/courses"><Library size={18} aria-hidden="true" />{t('instructorStudio.courses')}</Link>
    </nav>
  </StudioEntrance>
}
