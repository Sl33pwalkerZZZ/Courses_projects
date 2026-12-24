import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import api, { getAuthSession } from '../api'
import { useAuthSession } from '../hooks/useAuth'
import { agentTerminal, watchAgent } from '../utils/agentActivity'
import { SourceList } from '../components/learning/LearningShared'
import { runSeconds, runTitle } from '../utils/learning'
import './AgentActivity.css'

export default function AgentActivity() {
  const { t, i18n } = useTranslation()
  const session = useAuthSession()
  const [goal, setGoal] = useState('')
  const [profile, setProfile] = useState('tutor')
  const [history, setHistory] = useState([])
  const [selected, setSelected] = useState(null)
  const [run, setRun] = useState(null)
  const [events, setEvents] = useState([])
  const [pending, setPending] = useState(false)
  const [errors, setErrors] = useState({})
  const [refresh, setRefresh] = useState(0)
  const [historyState, setHistoryState] = useState('loading')
  const intent = useRef(null)
  const mutation = useRef(null)
  const alive = useRef(true)
  useEffect(() => {
    alive.current = true
    return () => { alive.current = false; mutation.current?.abort() }
  }, [])
  function report(error, scope = 'run') {
    const status = error.response?.status
    setErrors(previous => ({ ...previous, [scope]: status === 404 ? 'unavailable' : status === 503 ? 'chatOff' : [401, 403].includes(status) ? 'authError' : 'error' }))
  }
  function clearError(scope) { setErrors(previous => ({ ...previous, [scope]: '' })) }
  useEffect(() => {
    const controller = new AbortController()
    const generation = session.generation
    api.get('/agents/runs/', { signal: controller.signal }).then(({ data }) => {
      if (controller.signal.aborted || getAuthSession().generation !== generation) return
      setHistory(data); clearError('history'); setHistoryState('ready')
      if (data.length) setSelected(previous => previous || data[0].id)
    }).catch(error => {
      if (!controller.signal.aborted && getAuthSession().generation === generation) {
        setHistoryState('failed'); report(error, 'history')
      }
    })
    return () => controller.abort()
  }, [session.generation, refresh])
  useEffect(() => {
    if (!selected) return
    return watchAgent(api, selected, {
      generation: session.generation, getGeneration: () => getAuthSession().generation,
      update: (next, timeline) => {
        setRun(next); setEvents(timeline); clearError('run')
        setHistory(previous => [next, ...previous.filter(row => row.id !== next.id)].slice(0, 10))
      }, failed: report,
    })
  }, [selected, session.generation, refresh])
  async function mutate(event, cancel = false) {
    event.preventDefault()
    if (mutation.current || (!cancel && (!goal.trim() || (run && !agentTerminal(run.status))))) return
    const controller = new AbortController(); mutation.current = controller
    const generation = session.generation
    setPending(true); clearError('mutation')
    const signature = `${profile}:${goal.trim()}`
    if (!cancel && intent.current?.signature !== signature) intent.current = { signature, key: crypto.randomUUID() }
    try {
      const { data } = await api.post(cancel ? `/agents/runs/${run.id}/cancel/` : '/agents/runs/',
        cancel ? {} : { profile, goal: goal.trim(), idempotency_key: intent.current.key }, { signal: controller.signal })
      if (controller.signal.aborted || !alive.current || getAuthSession().generation !== generation) return
      setRun(data); setEvents([]); setSelected(data.id); setRefresh(value => value + 1)
      if (!cancel) intent.current = null
    } catch (error) {
      if (!controller.signal.aborted && alive.current && getAuthSession().generation === generation) report(error, 'mutation')
    } finally {
      if (mutation.current === controller) mutation.current = null
      if (alive.current && getAuthSession().generation === generation) setPending(false)
    }
  }
  const active = run && !agentTerminal(run.status)
  return <section className="agent-activity" aria-labelledby="agent-title">
    <header><Link to="/profile">{t('header.profile')}</Link><h1 id="agent-title">{t('agentActivity.title')}</h1>
      <p>{t('agentActivity.description')}</p></header>
    {Object.entries(errors).filter(([, error]) => error).map(([scope, error]) => <div role="alert" key={scope}><p>{t(`agentActivity.${error}`)}</p>
      <button className="academic-button secondary" onClick={() => setRefresh(value => value + 1)}>{t('agentActivity.retry')}</button></div>)}
    <div className="agent-workspace">
      <div className="agent-controls">
        <form onSubmit={mutate} aria-busy={pending}>
          <label htmlFor="agent-profile">{t('agentActivity.profile')}</label>
          <select id="agent-profile" value={profile} onChange={event => setProfile(event.target.value)} disabled={pending || Boolean(active)}>
            <option value="tutor">{t('agentActivity.tutor')}</option><option value="architect">{t('agentActivity.architect')}</option>
          </select>
          <label htmlFor="agent-goal">{t('agentActivity.goal')}</label>
          <textarea id="agent-goal" maxLength={1000} rows={5} required value={goal} disabled={pending || Boolean(active)} onChange={event => setGoal(event.target.value)} />
          <button className="academic-button" disabled={pending || Boolean(active) || !goal.trim()}>{t(`agentActivity.${pending ? 'sending' : 'start'}`)}</button>
        </form>
        <h2>{t('agentActivity.history')}</h2>
        {historyState === 'loading' && <p role="status">{t('agentActivity.loading')}</p>}
        {historyState === 'ready' && !history.length && <p>{t('agentActivity.empty')}</p>}
        <ul className="agent-history">{history.map(row => <li key={row.id}><button type="button" aria-current={row.id === selected ? 'true' : undefined}
          onClick={() => { if (row.id !== selected) { setRun(row); setEvents([]); setSelected(row.id) } }}>
          {runTitle(row)}<span>{row.task && row.task !== 'chat' && `${t(`agentActivity.tasks.${row.task}`)} · `}{t(`agentActivity.status.${row.status}`)}</span></button></li>)}</ul>
      </div>
      <div className="agent-execution">
        <h2>{t('agentActivity.timeline')}</h2>
        <p role="status" aria-live="polite">{run ? t(`agentActivity.status.${run.status}`) : t(`agentActivity.${selected ? 'loading' : 'choose'}`)}</p>
        {active && <button className="academic-button secondary" disabled={pending || run.cancel_requested} onClick={event => mutate(event, true)}>{t('agentActivity.cancel')}</button>}
        <ol className="agent-timeline" aria-label={t('agentActivity.timeline')}>{events.map(event => <li key={event.sequence}>
          {t(`agentActivity.events.${event.kind}`)}
          {event.data.tool && <span>{t(`agentActivity.tools.${event.data.tool}`)}{event.kind === 'tool.completed' && event.data.tool.startsWith('search') && ` · ${t('architect.found', { count: event.data.items })}`}</span>}
          {event.data.code && <span>{t(`architect.corrected.${event.data.code}`, { defaultValue: t('architect.corrected.default') })}</span>}
          {event.created_at && <time dateTime={event.created_at}>{new Intl.DateTimeFormat(i18n.resolvedLanguage, { timeStyle: 'medium' }).format(new Date(event.created_at))}</time>}
        </li>)}</ol>
        {events.length > 1 && !active && <p>{t('architect.duration', { count: runSeconds(events) })}</p>}
        <SourceList sources={run?.sources} title={t('architect.runSources')} />
        {run?.result && <section aria-labelledby="agent-answer"><h2 id="agent-answer">{t('agentActivity.answer')}</h2><p className="agent-answer">{run.result}</p></section>}
        {run?.status === 'failed' && <p role="alert">{t('agentActivity.failed')} <code>{run.error}</code></p>}
      </div>
    </div>
  </section>
}
