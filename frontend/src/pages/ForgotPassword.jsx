import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { getAuthSession, requestPasswordReset } from '../api'
import { useAuthSession } from '../hooks/useAuth'
import { createRecoveryAction, recoveryErrorKey } from '../utils/passwordRecovery'
import AuthLayout from '../components/AuthLayout'
import AuthField from '../components/AuthField'
import AuthError from '../components/AuthError'
import Button from '../components/ui/Button'

export function PasswordRecoveryForm() {
  const { t, i18n } = useTranslation()
  const [email, setEmail] = useState('')
  const [state, setState] = useState({ pending: false, error: null })
  const [sent, setSent] = useState(false)
  const action = useRef(null)
  useEffect(() => {
    const current = createRecoveryAction({
      request: ({ email: value, language }, options) => requestPasswordReset(value, language, options),
      getGeneration: () => getAuthSession().generation,
      onState: next => setState(previous => ({ ...previous, ...next })),
      onSuccess: () => setSent(true),
    })
    action.current = current
    return () => { current.dispose(); if (action.current === current) action.current = null }
  }, [])

  function submit(event) {
    event.preventDefault()
    action.current?.run({ email: email.trim(), language: i18n.resolvedLanguage || i18n.language })
  }

  return (
    <AuthLayout mode="recover">
      <h1 id="auth-title">{t('auth.recoverTitle')}</h1>
      <p className="auth-form-description">{t('auth.recoverFormDescription')}</p>
      {state.error && <AuthError>{t(recoveryErrorKey(state.error))}</AuthError>}
      <form className="auth-form" onSubmit={submit} aria-labelledby="auth-title" aria-busy={state.pending}>
        <AuthField name="email" type="email" label={t('auth.recoverEmail')} autoComplete="email" maxLength={254}
          value={email} onChange={event => { setEmail(event.target.value); setSent(false) }} disabled={state.pending} required />
        <Button className="auth-submit" type="submit" disabled={state.pending}>
          {t(state.pending ? 'auth.recoverSending' : sent ? 'auth.recoverRetry' : 'auth.recoverSend')}
        </Button>
      </form>
      <div className="auth-recovery-status" role="status" aria-live="polite" aria-atomic="true">
        {state.pending ? t('auth.recoverSending') : sent ? t('auth.recoverSent') : ''}
      </div>
      <p className="auth-switch"><Link to="/login">{t('auth.backToLogin')}</Link></p>
    </AuthLayout>
  )
}

export default function ForgotPassword() {
  const session = useAuthSession()
  return <PasswordRecoveryForm key={session.generation} />
}
