import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { ArrowUpRight, Search } from 'lucide-react'
import Button from '../ui/Button'
import useAuth from '../../hooks/useAuth'
import { useLearningStatus } from '../../hooks/useLearning'
import { matchCourses } from '../../utils/learning'
import './architect.css'

// The goal travels in router state, never in the URL.
export function GenerateOffer({ goal, variant = 'secondary' }) {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const authed = useAuth()
  const status = useLearningStatus()
  if (!authed) return <p>{t('architect.goal.signIn')} <Link to="/login">{t('header.login')}</Link></p>
  if (status === 'unavailable') return <p className="arch-muted">{t('architect.unavailable')}</p>
  return <Button variant={variant} onClick={() => navigate('/learn', { state: { goal } })}>{t('architect.goal.personal')}<ArrowUpRight size={16} aria-hidden="true" /></Button>
}

// Existing courses are offered first.
export default function LearningGoal({ courses }) {
  const { t } = useTranslation()
  const [goal, setGoal] = useState('')
  const [asked, setAsked] = useState('')
  const found = asked ? matchCourses(courses, asked) : []
  return <section className="arch-goal" aria-labelledby="learning-goal-title"><h2 id="learning-goal-title">{t('architect.goal.title')}</h2>
    <form onSubmit={event => { event.preventDefault(); setAsked(goal.trim()) }}><label htmlFor="learning-goal" className="sr-only">{t('architect.goal.label')}</label>
      <input id="learning-goal" value={goal} minLength={3} maxLength={500} required placeholder={t('architect.form.example')} onChange={event => setGoal(event.target.value)} />
      <Button type="submit"><Search size={18} aria-hidden="true" />{t('architect.goal.find')}</Button></form>
    <div aria-live="polite">{asked && <div className="arch-goal-result">
      {found.length > 0 ? <><h3>{t('architect.readyCourses')}</h3><ul>{found.map(course => <li key={course.id}><Link to={`/courses/${encodeURIComponent(course.slug)}`}>{course.title}<ArrowUpRight size={16} aria-hidden="true" /></Link></li>)}</ul></>
        : <p>{t(courses ? 'architect.goal.none' : 'architect.goal.noCatalog')}</p>}
      <GenerateOffer goal={asked} />
    </div>}</div></section>
}
