// A recovery request is independent of JWT refresh, but its UI still belongs
// to the session and mounted form that started it.
export function createRecoveryAction({ request, getGeneration, onState, onSuccess }) {
  const generation = getGeneration()
  let active = true
  let pending = null
  let controller = null
  const current = () => active && getGeneration() === generation
  return {
    run(payload) {
      if (!current()) return Promise.resolve(false)
      if (pending) return pending
      controller = new AbortController()
      const signal = controller.signal
      pending = Promise.resolve().then(() => request(payload, { signal })).then(() => {
        if (!current() || signal.aborted) return false
        onSuccess()
        return true
      }, error => {
        if (current() && !signal.aborted && error?.code !== 'ERR_CANCELED') onState({ pending: false, error })
        return false
      }).finally(() => {
        pending = null
        if (current() && !signal.aborted) onState({ pending: false })
      })
      onState({ pending: true, error: null })
      return pending
    },
    dispose() { active = false; controller?.abort() },
  }
}

export function readPasswordResetLink(fragment) {
  if (typeof fragment !== 'string' || fragment.length > 1024) return null
  const values = new URLSearchParams(fragment.replace(/^#/, ''))
  if (values.getAll('uid').length !== 1 || values.getAll('token').length !== 1) return null
  const uid = values.get('uid'), token = values.get('token')
  if (!uid || uid.length > 128 || /[^a-zA-Z0-9_-]/.test(uid)
    || !token || token.length > 256 || /[^a-zA-Z0-9_-]/.test(token)) return null
  return { uid, token }
}

export function recoveryErrorKey(error, confirmation = false) {
  const status = error?.response?.status
  const data = error?.response?.data
  if (status === 429) return 'auth.recoverThrottled'
  if (confirmation && data?.detail === 'password_reset_invalid') return 'auth.resetInvalid'
  if (confirmation && (data?.new_password || data?.new_password_confirm)) return 'auth.passwordPolicyError'
  return 'auth.recoverUnavailable'
}
