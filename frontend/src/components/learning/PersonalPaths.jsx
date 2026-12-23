import { Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { PathCard } from '../../pages/Learn'
import { useLearningResource, useLearningStatus } from '../../hooks/useLearning'
import { STUDENT_BASE } from '../../utils/learning'
import { LearningError } from './LearningShared'

export default function PersonalPaths() {
  return useLearningStatus() === 'available' ? <PersonalPathList /> : null
}

function PersonalPathList() {
  const { t } = useTranslation()
  const { data, error, reload } = useLearningResource(STUDENT_BASE)
  return <section className="arch-profile" aria-labelledby="profile-paths-title"><h2 id="profile-paths-title">{t('architect.myPaths')}</h2>
    <LearningError error={error} onRetry={reload} />
    {data?.plans.length > 0 ? <div className="arch-cards">{data.plans.slice(0, 4).map(plan => <PathCard key={plan.id} plan={plan} />)}</div> : data && <p>{t('architect.noPaths')}</p>}
    <p><Link to="/learn">{t('architect.allPaths')}</Link></p></section>
}
