import { useEffect, useId, useState } from 'react'
import { BookOpen, ChevronDown, Circle, CircleCheck, ListTree, ArrowLeft } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { motion } from 'motion/react'
import { useReducedMotion } from '../hooks/useMotionPreferences'
import { lessonCourseErrorKey, orderCurriculum } from '../utils/lessons'

function LessonCourseProgress({ enrollment, preview, progressLoading, progressError, onRefresh, courseTitle }) {
  const { t, i18n } = useTranslation()
  const percent = enrollment ? new Intl.NumberFormat(i18n.resolvedLanguage, {
    style: 'percent', maximumFractionDigits: 1,
  }).format(enrollment.progress_percent / 100) : null
  return <div className="lesson-outline-progress" aria-busy={progressLoading}>
    {enrollment ? <>
      <div className="lesson-outline-progress-label"><span>{t('profile.progress')}</span><strong>{percent}</strong></div>
      <progress max={100} value={enrollment.progress_percent} aria-label={t('profile.progressLabel', { course: courseTitle || enrollment.course.title })} />
      <p>{t('profile.lessonsCompleted', { completed: enrollment.completed_lessons, total: enrollment.total_lessons })}</p>
    </> : !progressLoading && !progressError && <p>{t('lessonWorkspace.previewOnly')}</p>}
    {!preview && progressLoading && <p role="status">{t('lessonWorkspace.updatingProgress')}</p>}
    {enrollment && progressError && <p>{t('lessonWorkspace.progressLastConfirmed')}</p>}
    {progressError && <div className="lesson-outline-progress-error" role="alert">
      <p>{t(lessonCourseErrorKey(progressError, 'progress'))}</p>
      <button className="lesson-text-button" type="button" aria-label={t('lessonWorkspace.retryProgress')} onClick={onRefresh} disabled={progressLoading}>{t('common.retry')}</button>
    </div>}
  </div>
}

export default function LessonCourseSidebar(props) {
  const { t } = useTranslation()
  if (props.course) return <CourseCurriculum {...props} />
  const { outlineError, outlineLoading, onRetryOutline, courseSlug, preview } = props
  const courseLink = preview ? `/instructor/courses/${encodeURIComponent(courseSlug)}/preview` : `/courses/${encodeURIComponent(courseSlug)}`
  return <aside className="lesson-course-sidebar lesson-outline-state" aria-label={t('lessonWorkspace.outline')}>
    <BookOpen size={22} aria-hidden="true" />
    {outlineError ? <div role="alert"><p>{t(lessonCourseErrorKey(outlineError, 'outline'))}</p>
      <button className="lesson-text-button" type="button" aria-label={t('lessonWorkspace.retryOutline')} onClick={onRetryOutline} disabled={outlineLoading}>{t('common.retry')}</button></div>
      : <p role="status">{t('common.loading')}</p>}
    <LessonCourseProgress {...props} />
    <Link to={courseLink}>{t('lessonWorkspace.backToCourse')}</Link>
  </aside>
}

function CourseCurriculum({ course, lessonId, completedIds = [], enrollment, preview = false, progressLoading, progressError, onRefresh }) {
  const { t, i18n } = useTranslation()
  const reducedMotion = useReducedMotion()
  const outlineId = useId()
  const modules = orderCurriculum(course.modules)
  const [expanded, setExpanded] = useState(() => new Set(
    modules.filter((module) => module.lessons.some((lesson) => lesson.id === Number(lessonId))).map((module) => module.id),
  ))
  const [compact, setCompact] = useState(() => typeof window !== 'undefined' && window.matchMedia('(max-width: 1024px)').matches)
  const [outlineOpen, setOutlineOpen] = useState(false)
  const completed = new Set(completedIds)
  const number = new Intl.NumberFormat(i18n.resolvedLanguage, { minimumIntegerDigits: 2 })

  useEffect(() => {
    const media = window.matchMedia('(max-width: 1024px)')
    const update = () => setCompact(media.matches)
    update()
    media.addEventListener('change', update)
    return () => media.removeEventListener('change', update)
  }, [])

  function toggleModule(id) {
    setExpanded((current) => {
      const next = new Set(current)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })
  }

  return <aside className="lesson-course-sidebar" aria-label={t('lessonWorkspace.outline')}>
    <details className="lesson-outline-disclosure" open={!compact || outlineOpen}
      onToggle={(event) => { if (compact) setOutlineOpen(event.currentTarget.open) }}>
      <summary className="lesson-outline-toggle"><ListTree size={19} aria-hidden="true" />
        <span>{t('lessonWorkspace.outline')}</span><ChevronDown size={18} aria-hidden="true" />
      </summary>
      <div className="lesson-outline-body">
        <div className="lesson-outline-course">
          <p className="eyebrow">{t('lessonWorkspace.yourCourse')}</p>
          <h2>{course.title}</h2>
          <Link className="lesson-outline-back" to={preview ? `/instructor/courses/${encodeURIComponent(course.slug)}/preview` : `/courses/${encodeURIComponent(course.slug)}`}>
            <ArrowLeft size={15} aria-hidden="true" />{t('lessonWorkspace.backToCourse')}
          </Link>
        </div>
        <LessonCourseProgress enrollment={enrollment} preview={preview} progressLoading={progressLoading}
          progressError={progressError} onRefresh={onRefresh} courseTitle={course.title} />
        <nav className="lesson-outline-modules" aria-label={t('lessonWorkspace.outline')}>
          {modules.map((module, index) => {
            const isExpanded = expanded.has(module.id)
            const buttonId = `${outlineId}-${module.id}`
            return <div className="lesson-outline-module" key={module.id}>
              <h3><button className="lesson-outline-module-toggle" type="button" id={buttonId} aria-expanded={isExpanded}
                aria-controls={`${buttonId}-panel`} onClick={() => toggleModule(module.id)}>
                <span className="lesson-outline-module-number">{number.format(module.order ?? index + 1)}</span>
                <span>{module.title}</span><ChevronDown size={16} aria-hidden="true" />
              </button></h3>
              <motion.div id={`${buttonId}-panel`} className="lesson-outline-panel" role="region" aria-labelledby={buttonId}
                aria-hidden={!isExpanded} inert={!isExpanded} initial={false}
                animate={isExpanded ? { height: 'auto', opacity: 1 } : { height: 0, opacity: 0 }}
                transition={{ duration: reducedMotion ? 0 : 0.18 }}>
                {module.lessons.length ? <ol className="lesson-outline-lessons">
                  {module.lessons.map((lesson, lessonIndex) => {
                    const isCurrent = lesson.id === Number(lessonId)
                    const isCompleted = completed.has(lesson.id)
                    return <li key={lesson.id}><Link className={`lesson-outline-link${isCompleted ? ' is-completed' : ''}`}
                      to={`/lessons/${lesson.id}`} state={{ courseSlug: course.slug, preview }} aria-current={isCurrent ? 'page' : undefined}>
                      {isCompleted ? <CircleCheck size={17} aria-hidden="true" /> : enrollment ? <Circle size={15} aria-hidden="true" />
                        : <><span aria-hidden="true">—</span><span className="sr-only">{t('lessonWorkspace.progressUnknown')}</span></>}
                      <span><span className="lesson-outline-lesson-number">{number.format(lesson.order ?? lessonIndex + 1)}</span>{lesson.title}</span>
                      {isCompleted && <span className="sr-only">{t('lessonWorkspace.completedLesson')}</span>}
                    </Link></li>
                  })}
                </ol> : <p className="lesson-outline-empty">{t('courseOverview.noLessons')}</p>}
              </motion.div>
            </div>
          })}
          {!modules.length && <p className="lesson-outline-empty"><BookOpen size={17} aria-hidden="true" />{t('courseOverview.noModules')}</p>}
        </nav>
      </div>
    </details>
  </aside>
}
