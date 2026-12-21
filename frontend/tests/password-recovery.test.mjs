import assert from 'node:assert/strict'
import { after, before, test } from 'node:test'
import { readFile } from 'node:fs/promises'
import axios, { AxiosError } from 'axios'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { MemoryRouter } from 'react-router-dom'
import { I18nextProvider } from 'react-i18next'
import { createInstance } from 'i18next'
import { createTestServer } from './helpers/vite.mjs'
import { loginForCourse, safeCourseReturn } from '../src/utils/authNavigation.js'
import { createRecoveryAction, readPasswordResetLink, recoveryErrorKey } from '../src/utils/passwordRecovery.js'

test('login return accepts only one exact course overview and preserves the normal home destination', () => {
  assert.equal(safeCourseReturn('/courses/ai-media-content'), '/courses/ai-media-content')
  assert.equal(safeCourseReturn('/courses/course_1'), '/courses/course_1')
  assert.equal(safeCourseReturn(null), '/')
  assert.equal(loginForCourse('ai-media-content'), '/login?returnTo=%2Fcourses%2Fai-media-content')
  assert.equal(loginForCourse('../../profile'), '/login')
})

for (const value of [
  '//evil.example', 'https://evil.example', 'javascript:alert(1)', '/\\evil.example',
  '/courses/../profile', '/profile', '/courses/good/lesson', '/courses/good?returnTo=//evil.example',
  '/courses/good#fragment', '/courses/%2f%2fevil.example', '/courses/%5cevil', '/courses/%252fevil',
  '/courses/%0aevil', '/courses/%00evil', '/courses/good\n', '/courses/%', '/courses/',
]) test(`unsafe login destination is refused: ${JSON.stringify(value)}`, () => {
  assert.equal(safeCourseReturn(value), '/')
})

test('reset fragment parsing accepts a single bounded pair without exposing it in markup', () => {
  assert.deepEqual(readPasswordResetLink('#uid=cWE&token=abc12-synthetic_token'), { uid: 'cWE', token: 'abc12-synthetic_token' })
  for (const invalid of ['', '#uid=a', '#token=b', '#uid=a&uid=b&token=c', '#uid=a&token=b&token=c',
    '#uid=a%0a&token=b', '#uid=a&token=https://evil.example', `#uid=a&token=${'a'.repeat(300)}`, '#uid=&token=b']) {
    assert.equal(readPasswordResetLink(invalid), null)
  }
})

function deferred() {
  let resolve, reject
  const promise = new Promise((yes, no) => { resolve = yes; reject = no })
  return { promise, resolve, reject }
}
const tick = () => new Promise(resolve => setImmediate(resolve))
function actionFixture() {
  const response = deferred(), calls = [], states = [], successes = []
  let generation = 1
  const action = createRecoveryAction({
    request: (payload, options) => { calls.push({ payload, options }); return response.promise },
    getGeneration: () => generation,
    onState: state => states.push(state), onSuccess: () => successes.push(true),
  })
  return { action, response, calls, states, successes, switchAccount: () => generation++ }
}

test('recovery action has a synchronous duplicate lock and clears pending after success', async () => {
  const f = actionFixture()
  const result = f.action.run({ email: 'synthetic@example.test' })
  assert.equal(f.action.run({ email: 'another@example.test' }), result)
  assert.deepEqual(f.states[0], { pending: true, error: null })
  await tick(); assert.equal(f.calls.length, 1)
  f.response.resolve({ detail: 'password_reset_requested' })
  assert.equal(await result, true)
  assert.equal(f.successes.length, 1)
  assert.deepEqual(f.states.at(-1), { pending: false })
  f.action.dispose()
})

test('failed requests preserve their input snapshot, show an error and allow explicit retry', async () => {
  const f = actionFixture(), payload = { new_password: 'synthetic-password', new_password_confirm: 'synthetic-password' }
  const result = f.action.run(payload); await tick()
  const error = { response: { status: 503 } }
  f.response.reject(error)
  assert.equal(await result, false)
  assert.equal(f.calls[0].payload, payload)
  assert.equal(f.states.find(state => state.error === error).pending, false)
  assert.equal(f.successes.length, 0)
  await f.action.run(payload)
  assert.equal(f.calls.length, 2)
  f.action.dispose()
})

for (const result of ['success', 'failure']) {
  test(`account switch discards late ${result} without publishing old status`, async () => {
    const f = actionFixture(), pending = f.action.run({ email: 'synthetic@example.test' })
    await tick(); const count = f.states.length; f.switchAccount()
    if (result === 'success') f.response.resolve({})
    else f.response.reject(new Error('late failure'))
    assert.equal(await pending, false)
    assert.equal(f.states.length, count)
    assert.equal(f.successes.length, 0)
    await f.action.run({}); assert.equal(f.calls.length, 1)
    f.action.dispose()
  })
}

test('unmount aborts and suppresses stale callbacks even when an adapter ignores abort', async () => {
  const f = actionFixture(), result = f.action.run({})
  await tick(); const count = f.states.length; f.action.dispose()
  assert.equal(f.calls[0].options.signal.aborted, true)
  f.response.resolve({}); assert.equal(await result, false)
  assert.equal(f.states.length, count); assert.equal(f.successes.length, 0)
  await f.action.run({}); assert.equal(f.calls.length, 1)
  const remounted = actionFixture(), next = remounted.action.run({}); await tick()
  remounted.response.resolve({}); assert.equal(await next, true)
  remounted.action.dispose()
})

test('only safe localized error categories are displayed for invalid, policy and network errors', () => {
  assert.equal(recoveryErrorKey({ response: { status: 429 } }), 'auth.recoverThrottled')
  assert.equal(recoveryErrorKey({ response: { status: 400, data: { detail: 'password_reset_invalid' } } }, true), 'auth.resetInvalid')
  assert.equal(recoveryErrorKey({ response: { status: 400, data: { new_password: ['Never display raw backend details'] } } }, true), 'auth.passwordPolicyError')
  assert.equal(recoveryErrorKey(new Error('private provider details')), 'auth.recoverUnavailable')
})

let apiInstance = 0
function token(account) {
  return `header.${Buffer.from(JSON.stringify({ user_id: account, exp: Math.floor(Date.now() / 1000) + 3600 })).toString('base64url')}.signature`
}
async function recoveryApi(handler) {
  const data = new Map([['access', token(1)], ['refresh', token(1)], ['auth-session', 'synthetic-session-a']])
  globalThis.localStorage = { getItem: key => data.get(key) ?? null, setItem: (key, value) => data.set(key, value), removeItem: key => data.delete(key) }
  globalThis.window = new EventTarget()
  const calls = []
  axios.defaults.adapter = async config => { calls.push(config); return handler(config) }
  const api = await import(`../src/api.js?recoverytest=${++apiInstance}`)
  return { api, data, calls }
}
const response = config => ({ config, data: { detail: 'password_reset_requested' }, status: 200, statusText: 'OK', headers: {} })

test('request and confirmation use the anonymous client without JWT, refresh, or automatic retries', async () => {
  const f = await recoveryApi(response)
  await f.api.requestPasswordReset('synthetic@example.test', 'kk')
  await f.api.confirmPasswordReset({ uid: 'cWE', token: 'synthetic_token', new_password: 'synthetic-password', new_password_confirm: 'synthetic-password' })
  assert.deepEqual(f.calls.map(call => call.url), ['/auth/password-reset/', '/auth/password-reset/confirm/'])
  assert.ok(f.calls.every(call => !call.headers.Authorization && !call.url.includes('synthetic_token')))
  assert.equal(JSON.parse(f.calls[0].data).language, 'kk')
  assert.equal(JSON.parse(f.calls[1].data).token, 'synthetic_token')
  assert.equal(f.data.get('auth-session'), 'synthetic-session-a')
})

test('a failed anonymous reset is not retried with JWT or token refresh', async () => {
  const f = await recoveryApi(config => { throw new AxiosError('Failure', 'ERR_BAD_RESPONSE', config, null, { ...response(config), status: 401 }) })
  await assert.rejects(f.api.requestPasswordReset('synthetic@example.test', 'en'), error => error.response.status === 401)
  assert.equal(f.calls.length, 1); assert.equal(f.calls[0].headers.Authorization, undefined)
  assert.equal(f.api.isAuthenticated(), true)
})

test('anonymous recovery responses from an obsolete session cannot be accepted by a new session', async () => {
  const finish = deferred(), started = deferred()
  const f = await recoveryApi(async config => { started.resolve(); await finish.promise; return response(config) })
  const pending = f.api.requestPasswordReset('synthetic@example.test', 'ru')
  const rejection = assert.rejects(pending, error => error.code === 'ERR_CANCELED')
  await started.promise
  f.data.set('access', token(2)); f.data.set('refresh', token(2)); f.data.set('auth-session', 'synthetic-session-b')
  window.dispatchEvent(new Event('auth-change')); finish.resolve()
  await rejection
  assert.equal(f.calls.length, 1)
  assert.equal(f.data.get('auth-session'), 'synthetic-session-b')
})

let server, Forgot, Reset, Login
const locales = new Map()
before(async () => {
  server = await createTestServer()
  Forgot = (await server.ssrLoadModule('/src/pages/ForgotPassword.jsx')).PasswordRecoveryForm
  Reset = (await server.ssrLoadModule('/src/pages/ResetPassword.jsx')).PasswordResetForm
  Login = (await server.ssrLoadModule('/src/pages/Login.jsx')).default
  for (const language of ['ru', 'kk', 'en']) {
    const dictionary = JSON.parse(await readFile(new URL(`../src/i18n/locales/${language}.json`, import.meta.url), 'utf8'))
    const i18n = createInstance()
    await i18n.init({ lng: language, resources: { [language]: { translation: dictionary } }, interpolation: { escapeValue: false } })
    locales.set(language, i18n)
  }
})
after(async () => { await server?.close() })
function markup(Component, props, language) {
  return renderToStaticMarkup(createElement(I18nextProvider, { i18n: locales.get(language) }, createElement(MemoryRouter, null, createElement(Component, props))))
}
for (const language of ['ru', 'kk', 'en']) {
  test(`recovery and reset forms preserve translated accessible authentication patterns in ${language}`, () => {
    const forgot = markup(Forgot, {}, language)
    assert.match(forgot, /type="email"/)
    assert.match(forgot, /autoComplete="email"/)
    assert.match(forgot, /aria-busy="false"/)
    assert.match(forgot, /role="status" aria-live="polite" aria-atomic="true"/)
    assert.match(forgot, /href="\/login"/)
    const reset = markup(Reset, { resetLink: { uid: 'cWE', token: 'never_in_the_DOM' } }, language)
    assert.equal((reset.match(/autoComplete="new-password"/g) || []).length, 2)
    assert.doesNotMatch(reset, /never_in_the_DOM/)
    const invalid = markup(Reset, { resetLink: null }, language)
    assert.match(invalid, /role="alert"/)
    assert.doesNotMatch(invalid, /<form/)
    assert.match(invalid, /href="\/forgot-password"/)
    const login = markup(Login, {}, language)
    assert.match(login, /href="\/forgot-password"/)
    for (const html of [forgot, reset, invalid, login]) assert.doesNotMatch(html, /auth\.[a-zA-Z]+/)
  })
}

test('reset fragments are removed before interaction and forms dispose their own StrictMode-safe action', async () => {
  const reset = await readFile(new URL('../src/pages/ResetPassword.jsx', import.meta.url), 'utf8')
  assert.match(reset, /useLayoutEffect\(/)
  assert.match(reset, /window.history.replaceState/)
  assert.match(reset, /current.dispose\(\)/)
  assert.match(reset, /if \(password !== confirmation\)/)
  assert.doesNotMatch(reset, /console\.|localStorage|sessionStorage|navigate\(/)
})

test('removed reset forms transfer focus to a useful completion or invalid-link message', async () => {
  const reset = await readFile(new URL('../src/pages/ResetPassword.jsx', import.meta.url), 'utf8')
  assert.match(reset, /if \(complete\) confirmationRef\.current\?\.focus\(\)/)
  assert.match(reset, /else if \(invalid\) invalidRef\.current\?\.focus\(\)/)
  const html = markup(Reset, { resetLink: null }, 'en')
  assert.match(html, /tabindex="-1" class="auth-recovery-invalid"/)
})
