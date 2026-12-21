import { useTranslation } from 'react-i18next'
import { useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { login } from '../api'
import { ArrowUpRight } from 'lucide-react'
import AuthLayout from '../components/AuthLayout'
import AuthField from '../components/AuthField'
import Button from '../components/ui/Button'
import AuthError from '../components/AuthError'
import { safeCourseReturn } from '../utils/authNavigation'

export default function Login() {
  const { t } = useTranslation()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState(null)
  const [submitting, setSubmitting] = useState(false)
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()

  async function handleSubmit(e) {
    e.preventDefault()
    if (submitting) return
    setError(null)
    setSubmitting(true)
    try {
      await login(username, password)
      const destinations = searchParams.getAll('returnTo')
      navigate(safeCourseReturn(destinations.length === 1 ? destinations[0] : null), { replace: true })
    } catch (err) {
      setError(err.response?.status === 401 ? 'auth.loginError' : 'auth.connectionError')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <AuthLayout mode="login">
      <h1 id="auth-title">{t('auth.loginTitle')}</h1>
      <p className="auth-form-description">{t('auth.loginFormDescription')}</p>
      <form className="auth-form" onSubmit={handleSubmit} aria-labelledby="auth-title" aria-busy={submitting}>
        {error && <AuthError>{t(error)}</AuthError>}
        <AuthField name="username" label={t('auth.username')} autoComplete="username" maxLength={150}
          value={username} onChange={(e) => setUsername(e.target.value)} disabled={submitting} required />
        <AuthField name="password" label={t('auth.password')} type="password" autoComplete="current-password"
          value={password} onChange={(e) => setPassword(e.target.value)} disabled={submitting} required />
        <Button className="auth-submit" type="submit" disabled={submitting}>
          {t(submitting ? 'auth.signingIn' : 'auth.login')} <ArrowUpRight size={17} aria-hidden="true" />
        </Button>
      </form>
      <p className="auth-secondary-action"><Link to="/forgot-password">{t('auth.forgotPassword')}</Link></p>
      <p className="auth-switch">{t('auth.noAccount')} <Link to="/register">{t('auth.register')}</Link></p>
    </AuthLayout>
  )
}
