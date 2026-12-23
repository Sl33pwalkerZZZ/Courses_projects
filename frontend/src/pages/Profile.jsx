import { useEffect, useRef, useState } from 'react'
import { ArrowUpRight, BookOpen, CircleCheck, UserRound } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import api, { getAuthSession } from '../api'
import { useAuthSession } from '../hooks/useAuth'
import { loadProfile, profileAccessError } from '../utils/profileLoading'
import EnrollmentApplications from '../components/EnrollmentApplications'
import ProfileLearningActivity from '../components/ProfileLearningActivity'
import PersonalPaths from '../components/learning/PersonalPaths'
import MyCertificates, { CertificateNameConfirmation } from '../components/certificates/Certificates'
import './Profile.css'

export function EnrollmentCard({ enrollment }) {
  const { t, i18n } = useTranslation()
  const { id, course, total_lessons, completed_lessons, progress_percent, is_completed, next_lesson_id, next_lesson_title } = enrollment
  const titleId = `enrollment-course-${id}`
  const percentage = new Intl.NumberFormat(i18n.resolvedLanguage, {
    style: 'percent', maximumFractionDigits: 1,
  }).format(progress_percent / 100)
  const lessonCount = t('profile.lessonsCompleted', { completed: completed_lessons, total: total_lessons })

  return (
    <article className="profile-course-card" aria-labelledby={titleId}>
        <div className="profile-course-topline">
          <span className="profile-course-direction">{course.direction.name}</span>
          {is_completed && <span className="profile-completed"><CircleCheck size={15} aria-hidden="true" />{t('profile.completed')}</span>}
        </div>
        <h3 id={titleId}><Link to={`/courses/${encodeURIComponent(course.slug)}`}>{course.title}</Link></h3>
        <p className="profile-course-description">{course.description}</p>
        <div className="profile-course-meta">
          <span><UserRound size={14} aria-hidden="true" />{course.author}</span>
          <span>{t(`levels.${course.level}`, { defaultValue: course.level })}</span>
        </div>
        <div className="profile-progress-layout">
          <div className="profile-course-progress">
            <div className="profile-progress-heading"><span>{t('profile.progress')}</span><strong>{percentage}</strong></div>
            <progress className="profile-progress-bar" max={100} value={progress_percent}
              aria-label={t('profile.progressLabel', { course: course.title })} aria-valuetext={`${lessonCount} · ${percentage}`} />
            <p className="profile-lesson-count">{lessonCount}</p>
          </div>
        </div>
        <div className="profile-course-actions">
          {!is_completed && next_lesson_id != null ? (
            <>
              <p className="profile-next-lesson">{t('profile.nextLesson', { title: next_lesson_title })}</p>
              <Link className="academic-button profile-continue" to={`/lessons/${next_lesson_id}`}
                aria-label={t('profile.continueLesson', { course: course.title, lesson: next_lesson_title })}>
                {t('profile.continueLearning')} <ArrowUpRight size={17} aria-hidden="true" />
              </Link>
            </>
          ) : (
            <>
              {!is_completed && <p className="profile-next-lesson">{t('profile.noLessons')}</p>}
              <Link className="profile-curriculum-link" to={`/courses/${encodeURIComponent(course.slug)}`}>
                {t('profile.viewCurriculum')} <ArrowUpRight size={16} aria-hidden="true" />
              </Link>
            </>
          )}
        </div>
    </article>
  )
}

// API order is retained; this is an available continuation, not inferred recency.
export function ContinueLearning({ enrollments, error }) {
  const { t } = useTranslation()
  if (!enrollments?.length) return null
  const next = enrollments.find(item => !item.is_completed && item.next_lesson_id != null)
  return <section className="profile-resume" aria-labelledby="profile-resume-title">
    <div>
      <h2 id="profile-resume-title">{t('profile.continueLearning')}</h2>
      {error && <p className="profile-resume-notice">{t('profile.lastConfirmed')}</p>}
      {next ? <>
        <p className="profile-resume-course">{next.course.title}</p>
        <p className="profile-next-lesson">{t('profile.nextLesson', { title: next.next_lesson_title })}</p>
      </> : <p>{t('profile.noContinuation')}</p>}
    </div>
    {next ? <Link className="academic-button" to={`/lessons/${next.next_lesson_id}`}
      aria-label={t('profile.continueLesson', { course: next.course.title, lesson: next.next_lesson_title })}>
      {t('profile.continueLearning')} <ArrowUpRight size={18} aria-hidden="true" />
    </Link> : <a className="profile-curriculum-link" href="#profile-learning">{t('profile.coursesTitle')}</a>}
  </section>
}

export function ProfileLearningSections({ enrollments = null, loading = false, error = null, onRetry, isStudent = false }) {
  const { t } = useTranslation()
  return <>
    <section id="profile-learning" aria-labelledby="profile-courses-title" aria-busy={loading}>
      <div className="profile-courses-heading">
        <h2 id="profile-courses-title">{t('profile.coursesTitle')}</h2>
        <p>{t('profile.coursesDescription')}</p>
        {onRetry && !error && <button className="profile-refresh" type="button" onClick={onRetry} disabled={loading}>{t('profile.refreshCourses')}</button>}
      </div>
      {error && <div className="catalog-state" role="alert">
        <p>{t(profileAccessError(error) ? 'profile.accessError' : 'profile.coursesError')}</p>
        {enrollments !== null && <p>{t('profile.lastConfirmed')}</p>}
        <button className="academic-button" type="button" onClick={onRetry} disabled={loading}>{t('common.retry')}</button>
        {profileAccessError(error) && <Link to="/login">{t('header.login')}</Link>}
      </div>}
      {loading && <p role="status">{t('common.loading')}</p>}
      {enrollments === null ? null : enrollments.length ? (
        <div className="profile-course-grid">
          {enrollments.map(enrollment => <EnrollmentCard key={enrollment.id} enrollment={enrollment} />)}
        </div>
      ) : (
        <div className="catalog-state">
          <BookOpen size={30} aria-hidden="true" /><h3>{t('profile.emptyTitle')}</h3>
          <p>{t('profile.emptyDescription')}</p>
          <Link className="academic-button" to="/">{t('header.catalog')}</Link>
        </div>
      )}
    </section>
    <EnrollmentApplications />
    {isStudent && <CertificateNameConfirmation />}
    <MyCertificates />
  </>
}

export default function Profile() {
  const session = useAuthSession()
  const { t } = useTranslation()
  return session.authenticated ? <ProfileWorkspace key={session.generation} />
    : <section className="profile-page catalog-state" role="status"><h1>{t('header.profile')}</h1>
      <p>{t('profile.signIn')}</p><Link className="academic-button" to="/login">{t('header.login')}</Link></section>
}

function ProfileWorkspace() {
  const [accountState, setAccount] = useState({ data: null, loading: true, error: null })
  const [enrollments, setEnrollments] = useState({ data: null, loading: true, error: null })
  const requests = useRef(null)

  useEffect(() => {
    const loader = loadProfile(api, { onAccount: setAccount, onEnrollments: setEnrollments,
      getGeneration: () => getAuthSession().generation })
    requests.current = loader
    return () => { loader.dispose(); if (requests.current === loader) requests.current = null }
  }, [])

  const retryAccount = () => requests.current?.retryAccount()
  const retryEnrollments = () => requests.current?.retryEnrollments()

  return <ProfileDashboard accountState={accountState} enrollments={enrollments}
    retryAccount={retryAccount} retryEnrollments={retryEnrollments} />
}

export function ProfileDashboard({ accountState, enrollments, retryAccount, retryEnrollments }) {
  const { t } = useTranslation()
  const account = accountState.data
  return (
    <section className="profile-page" aria-labelledby="profile-title">
      <header className="profile-heading">
        <h1 id="profile-title">{t('header.profile')}</h1>
        <Link to="/agents">{t('agentActivity.title')}</Link>
        {account && (
          <div className="profile-account">
            <span className="profile-avatar"><UserRound size={24} aria-hidden="true" /></span>
            <div>
              <p className="profile-username">{account.username}</p>
              <dl className="profile-account-details">
                <div><dt>{t('auth.email')}</dt><dd>{account.email || t('profile.emailNotProvided')}</dd></div>
                <div><dt>{t('profile.role')}</dt><dd><span className="profile-role-badge">
                  {t(`profile.roles.${account.role}`, { defaultValue: account.role })}
                </span></dd></div>
              </dl>
            </div>
            <button className="profile-refresh" type="button" onClick={retryAccount} disabled={accountState.loading}>{t('profile.refreshAccount')}</button>
          </div>
        )}
      </header>
      <ContinueLearning enrollments={enrollments.data} error={enrollments.error} />
      <PersonalPaths />
      <nav className="profile-section-navigation" aria-label={t('studentVisual.profileNavigation')}>
        <a href="#profile-learning">{t('profile.coursesTitle')}</a>
        <a href="#profile-applications-title">{t('enrollment.applicationsTitle')}</a>
        {account?.role === 'student' && <a href="#certificate-name-title">{t('certificates.nameTitle')}</a>}
        <a href="#my-certificates-title">{t('certificates.myTitle')}</a>
        <a href="#profile-activity-title">{t('studentVisual.activity')}</a>
      </nav>
      {accountState.error && <div className="catalog-state" role="alert">
        <h2>{t('profile.errorTitle')}</h2>
        <p>{t(profileAccessError(accountState.error) ? 'profile.accessError' : 'profile.error')}</p>
        {account && <p>{t('profile.lastConfirmed')}</p>}
        <button className="academic-button" type="button" onClick={retryAccount} disabled={accountState.loading}>{t('common.retry')}</button>
        {profileAccessError(accountState.error) && <Link className="profile-sign-in" to="/login">{t('header.login')}</Link>}
      </div>}
      {accountState.loading && <p className="profile-loading" role="status">{t('common.loading')}</p>}
      <ProfileLearningSections enrollments={enrollments.data} loading={enrollments.loading} error={enrollments.error}
        onRetry={retryEnrollments} isStudent={account?.role === 'student'} />
      <ProfileLearningActivity />
    </section>
  )
}
