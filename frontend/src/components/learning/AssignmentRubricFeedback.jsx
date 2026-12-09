import { useTranslation } from 'react-i18next'
import { rubricCriteria } from '../../utils/instructorStudio'
import './assignmentInstructions.css'

export default function AssignmentRubricFeedback({ scores }) {
  const { t, i18n } = useTranslation()
  if (!scores || typeof scores !== 'object' || Array.isArray(scores)) return null
  const criteria = rubricCriteria.filter(key => Object.hasOwn(scores, key) && Number.isInteger(scores[key]) && scores[key] >= 0 && scores[key] <= 25)
  if (!criteria.length) return null
  const complete = criteria.length === rubricCriteria.length
  const number = new Intl.NumberFormat(i18n.resolvedLanguage)
  return <section className="assignment-rubric-feedback" aria-label={t('instructorStudio.assignmentReview.rubricTitle')}>
    <h4>{t('instructorStudio.assignmentReview.rubricTitle')}</h4>
    <dl className="assignment-instructions-rubric">{criteria.map(key => <div key={key}>
      <dt>{t(`instructorStudio.assignmentReview.rubric.${key}`)}</dt><dd>{number.format(scores[key])} / {number.format(25)}</dd>
    </div>)}</dl>
    {complete ? <p className="assignment-submission-rubric">{t('assignmentSubmission.rubricTotal', { total: criteria.reduce((sum, key) => sum + scores[key], 0) })}</p>
      : <p className="assignment-rubric-partial">{t('assignmentSubmission.rubricPartial')}</p>}
  </section>
}
