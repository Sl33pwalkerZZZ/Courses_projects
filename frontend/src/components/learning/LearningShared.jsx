import { useEffect, useId, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { ExternalLink } from 'lucide-react'
import api from '../../api'
import Button from '../ui/Button'
import { useAgentRun, useLearningAction } from '../../hooks/useLearning'
import { runSeconds, runSteps } from '../../utils/learning'
import { agentTerminal } from '../../utils/agentActivity'
import './architect.css'

export function LearningError({ error, onRetry }) {
  const { t } = useTranslation()
  if (!error) return null
  return <div className="v2-notice v2-notice--error arch-error" role="alert"><p>{t(`architect.errors.${error.code}`)}</p>
    {error.details?.length > 0 && <ul>{error.details.map(detail => <li key={detail}>{detail}</li>)}</ul>}
    {onRetry && <Button variant="secondary" onClick={onRetry}>{t('common.retry')}</Button>}</div>
}

export function LearningState({ resource, children }) {
  const { t } = useTranslation()
  if (!resource.data) return resource.error ? <LearningError error={resource.error} onRetry={resource.error.code === 'missing' ? null : resource.reload} />
    : <p role="status">{t('common.loading')}</p>
  return <>{resource.error && <LearningError error={resource.error} onRetry={resource.reload} />}{children(resource.data)}</>
}

export function Field({ label, hint, multiline = false, options, ...props }) {
  const id = useId()
  const shared = { id, 'aria-describedby': hint ? `${id}-hint` : undefined, ...props }
  return <div className="arch-field"><label htmlFor={id}>{label}</label>
    {options ? <select {...shared}>{options.map(([value, text]) => <option key={value} value={value}>{text}</option>)}</select>
      : multiline ? <textarea rows={3} {...shared} /> : <input {...shared} />}
    {hint && <small id={`${id}-hint`}>{hint}</small>}</div>
}

export function ModeNotice({ capabilities }) {
  const { t } = useTranslation()
  if (!capabilities) return null
  return <p className="arch-mode"><strong>{t(`architect.mode.${capabilities.provider}`)}</strong> {t(`architect.modeText.${capabilities.provider}`)}{' '}
    {t(capabilities.web_search ? 'architect.webOn' : 'architect.webOff')}</p>
}

export function SourceList({ sources, title }) {
  const { t } = useTranslation()
  if (!sources?.length) return null
  return <section className="arch-sources"><h3>{title || t('architect.sources')}</h3><ul>{sources.map(source => <li key={source.id}>
    {source.url ? <a href={source.url} target="_blank" rel="noopener noreferrer">{source.title}<ExternalLink size={14} aria-hidden="true" /><span className="sr-only"> {t('architect.newTab')}</span></a> : source.title}
    <small>{t(`architect.sourceKind.${source.kind}`)}{source.was_read !== undefined && ` · ${t(source.was_read ? 'architect.sourceRead' : 'architect.sourceFound')}`}</small></li>)}</ul></section>
}

export function Warnings({ items }) {
  if (!items?.length) return null
  return <ul className="v2-notice v2-notice--warning arch-warnings">{items.map(item => <li key={item}>{item}</li>)}</ul>
}

// Everything shown here comes from persisted run events: no hidden reasoning, prompts or raw data.
export function RunProgress({ runId, title, onSettled }) {
  const { t } = useTranslation()
  const { run, events, error, retry } = useAgentRun(runId, onSettled)
  const action = useLearningAction()
  const [seconds, setSeconds] = useState(0)
  const active = !run || !agentTerminal(run.status)
  useEffect(() => {
    if (!active) return
    const started = Date.now()
    const timer = setInterval(() => setSeconds(Math.round((Date.now() - started) / 1000)), 1000)
    return () => clearInterval(timer)
  }, [active, runId])
  const steps = runSteps(events)
  return <section className="arch-run" aria-label={title} aria-busy={active}>
    <header><h2>{title}</h2><p role="status">{run ? t(`agentActivity.status.${run.status}`) : t('common.loading')}
      {run?.cancel_requested && active && ` · ${t('architect.cancelling')}`}</p>
      <p className="arch-muted" aria-hidden="true">{t('architect.seconds', { count: active ? seconds : runSeconds(events) })}</p></header>
    <RunSteps steps={steps} />
    <SourceList sources={run?.sources} title={t('architect.runSources')} />
    {error && <LearningError error={error} onRetry={retry} />}
    {action.error && <LearningError error={action.error} />}
    {active && <Button variant="secondary" disabled={Boolean(action.busy) || run?.cancel_requested}
      onClick={() => action.run('cancel', signal => api.post(`/agents/runs/${runId}/cancel/`, {}, { signal }))}>{t('agentActivity.cancel')}</Button>}
  </section>
}

export function RunSteps({ steps }) {
  const { t } = useTranslation()
  if (!steps.length) return null
  return <ol className="arch-steps">{steps.map(step => <li key={step.sequence} data-state={step.state}>
    <span>{step.tool ? t(`agentActivity.tools.${step.tool}`) : t(`agentActivity.events.${step.kind}`)}</span>
    <small>{[step.state === 'active' ? t('architect.stepActive') : step.state === 'corrected' ? t(`architect.corrected.${step.code}`, { defaultValue: t('architect.corrected.default') })
      : step.tool?.startsWith('search') ? t('architect.found', { count: step.items || 0 }) : '',
    step.seconds >= 1 ? t('architect.seconds', { count: Math.round(step.seconds) }) : ''].filter(Boolean).join(' · ')}</small></li>)}</ol>
}
