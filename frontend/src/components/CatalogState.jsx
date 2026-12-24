import { Library, SearchX, WifiOff } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { useLearningStatus } from '../hooks/useLearning'
import Button from './ui/Button'
import Surface from './ui/Surface'
import { GenerateOffer } from './learning/LearningGoal'

// goal: what the visitor searched for without success; the generator accepts 3-500 characters.
export function CatalogState({ kind, onAction, goal = '' }) {
  const { t } = useTranslation()
  const generator = useLearningStatus()
  const error = kind === 'error'
  const filtered = kind === 'filtered'
  const Icon = error ? WifiOff : filtered ? SearchX : Library
  const title = error ? 'studio.catalogErrorTitle' : filtered ? 'catalog.emptyTitle' : 'studio.catalogEmptyTitle'
  const offer = filtered && goal.length >= 3 && goal.length <= 500 && generator !== 'unavailable'
  const description = error ? 'catalog.error' : filtered ? 'catalog.emptyDescription' : 'catalog.noCoursesDescription'
  return (
    <Surface className="catalog-state" role={error ? 'alert' : undefined}>
      <span className="studio-state-icon"><Icon size={24} strokeWidth={1.75} aria-hidden="true" /></span>
      <h3>{t(offer ? 'architect.goal.offerTitle' : title)}</h3>
      <p>{offer ? t('architect.goal.offer', { goal }) : t(description)}</p>
      {offer && <div className="catalog-offer"><GenerateOffer goal={goal} variant="primary" /></div>}
      {(error || filtered) && <Button variant={offer ? 'ghost' : undefined} onClick={onAction}>{t(error ? 'common.retry' : 'common.reset')}</Button>}
    </Surface>
  )
}

export function CatalogSkeleton() {
  return (
    <div className="academic-course-grid" aria-hidden="true">
      {[0, 1, 2].map((index) => <Surface key={index} className="course-skeleton">
        <div className="studio-skeleton-heading"><i /><span /></div>
        <span /><span /><span /><span />
      </Surface>)}
    </div>
  )
}
