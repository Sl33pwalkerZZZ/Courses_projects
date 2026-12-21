import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { confirmPasswordReset, getAuthSession } from '../api'
import { useAuthSession } from '../hooks/useAuth'
import { createRecoveryAction, readPasswordResetLink, recoveryErrorKey } from '../utils/passwordRecovery'
import AuthLayout from '../components/AuthLayout'
import AuthField from '../components/AuthField'
import AuthError from '../components/AuthError'
import Button from '../components/ui/Button'

export function PasswordResetForm({ resetLink }) {
  const { t } = useTranslation()
  const [password, setPassword] = useState('')
  const [confirmation, setConfirmation] = useState('')
  const [state, setState] = useState({ pending: false, error: null })
  const [validation, setValidation] = useState(null)
  const [complete, setComplete] = useState(false)
  const action = useRef(null)
  const confirmationRef = useRef(null)
  const invalidRef = useRef(null)
  useEffect(() => {
    const current = createRecoveryAction({
      request: confirmPasswordReset,
      getGeneration: () => getAuthSession().generation,
      onState: next => setState(previous => ({ ...previous, ...next })),
      onSuccess: () => { setComplete(true); setPassword(''); setConfirmation('') },
    })
    action.current = current
    return () => { current.dispose(); if (action.current === current) action.current = null }
  }, [])

  function submit(event) {
    event.preventDefault()
    if (!resetLink || complete) return
    setValidation(null)
    if (password !== confirmation) { setValidation('auth.passwordMismatch'); return }
    action.current?.run({ ...resetLink, new_password: password, new_password_confirm: confirmation })
  }
  const error = validation || (state.error && recoveryErrorKey(state.error, true))
  const invalid = !resetLink || error === 'auth.resetInvalid'
  useEffect(() => {
    if (complete) confirmationRef.current?.focus()
    else if (invalid) invalidRef.current?.focus()
  }, [complete, invalid])

  return (
    <AuthLayout mode="recover">
      <h1 id="auth-title">{t('auth.resetTitle')}</h1>
      <p className="auth-form-description">{t('auth.resetFormDescription')}</p>
      {invalid ? <div ref={invalidRef} tabIndex={-1} className="auth-recovery-invalid"><AuthError>{t('auth.resetInvalid')}</AuthError></div> : error && <AuthError>{t(error)}</AuthError>}
      {!invalid && !complete && (
        <form className="auth-form" onSubmit={submit} aria-labelledby="auth-title" aria-busy={state.pending}>
          <AuthField name="new-password" label={t('auth.newPassword')} type="password" autoComplete="new-password"
            value={password} onChange={event => setPassword(event.target.value)} disabled={state.pending} required />
          <AuthField name="confirm-new-password" label={t('auth.confirmNewPassword')} type="password" autoComplete="new-password"
            value={confirmation} onChange={event => setConfirmation(event.target.value)} disabled={state.pending} required />
          <Button className="auth-submit" type="submit" disabled={state.pending}>
            {t(state.pending ? 'auth.resetSubmitting' : 'auth.resetSubmit')}
          </Button>
        </form>
      )}
      <div ref={confirmationRef} tabIndex={-1} className="auth-recovery-status" role="status" aria-live="polite" aria-atomic="true">
        {state.pending ? t('auth.resetSubmitting') : complete ? t('auth.resetComplete') : ''}
      </div>
      {invalid && <p className="auth-secondary-action"><Link to="/forgot-password">{t('auth.recoverTitle')}</Link></p>}
      <p className="auth-switch"><Link to="/login">{t('auth.backToLogin')}</Link></p>
    </AuthLayout>
  )
}

export default function ResetPassword() {
  const session = useAuthSession()
  const [resetLink] = useState(() => readPasswordResetLink(typeof window === 'undefined' ? '' : window.location.hash))
  useLayoutEffect(() => {
    if (window.location.hash) window.history.replaceState(window.history.state, '', `${window.location.pathname}${window.location.search}`)
  }, [])
  return <PasswordResetForm key={session.generation} resetLink={resetLink} />
}
