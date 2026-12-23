import { useRef } from 'react'
import { useTranslation } from 'react-i18next'
import { ArrowUpRight, CircleAlert, CircleCheck, CircleDashed, LoaderCircle, FileText } from 'lucide-react'
import api from '../../api'
import Button from '../ui/Button'
import { createIntent } from '../../utils/learning'

const ICONS = { not_ready: CircleDashed, generating: LoaderCircle, ready: FileText, error: CircleAlert }

export function UnitStatus({ unit }) {
  const { t } = useTranslation()
  const Icon = unit.completed ? CircleCheck : ICONS[unit.status]
  return <span className="arch-unit-status" data-status={unit.completed ? 'completed' : unit.status}><Icon size={16} aria-hidden="true" />{t(`architect.unitStatus.${unit.completed ? 'completed' : unit.status}`)}</span>
}

// Preparation state of every lesson; one bounded run at a time.
export default function PlanUnits({ plan, base, action, onChange, open, regenerate = false, locked = false }) {
  const { t } = useTranslation()
  const intent = useRef(null)
  const running = plan.units.some(unit => unit.status === 'generating')
  const pending = plan.units.some(unit => ['not_ready', 'error'].includes(unit.status))
  async function prepare(unit) {
    intent.current ??= createIntent()
    const key = intent.current.key([plan.id, unit.key, unit.version, unit.status])
    const data = await action.run(`prepare-${unit.key}`, signal => api.post(`${base}${plan.id}/units/${unit.key}/prepare/`, { idempotency_key: key }, { signal }))
    intent.current.done()
    if (data) onChange()
  }
  const all = method => action.run('all', signal => api[method](`${base}${plan.id}/prepare-all/`, method === 'post' ? {} : { signal }, { signal })).then(data => data && onChange(data))
  return <section aria-labelledby="units-title"><div className="arch-heading"><h2 id="units-title">{t('architect.lessons')}</h2>
    {!locked && (plan.auto_prepare ? <Button variant="secondary" disabled={Boolean(action.busy)} onClick={() => all('delete')}>{t('architect.stopAll')}</Button>
      : pending && <Button variant="secondary" disabled={Boolean(action.busy) || running} onClick={() => all('post')}>{t('architect.prepareAll')}</Button>)}</div>
    <ol className="arch-units">{plan.units.map(unit => <li key={unit.key}>
      <div><h3>{unit.outline.title}</h3><p>{unit.outline.summary}</p>
        <p className="arch-unit-meta"><UnitStatus unit={unit} /><span>{t('architect.minutes', { count: unit.outline.minutes })}</span>
          {unit.required > 0 && !regenerate && <span>{t('architect.tasksDone', { done: unit.done, total: unit.required })}</span>}
          {unit.version && regenerate && <span>{t('architect.version', { number: unit.version })} · {t(`architect.origin.${unit.origin}`)}</span>}</p>
        {unit.error && <p className="error">{t(`architect.runErrors.${unit.error}`, { defaultValue: t('architect.runErrors.default') })} <code>{unit.error}</code></p>}</div>
      <div className="arch-actions">{unit.version && open(unit)}
        {!locked && (!unit.version || regenerate) && unit.status !== 'generating' && <Button variant="secondary" disabled={Boolean(action.busy) || running}
          aria-label={t(unit.version ? 'architect.regenerateUnit' : 'architect.prepareUnit', { title: unit.outline.title })} onClick={() => prepare(unit)}>
          {t(unit.version ? 'architect.regenerate' : unit.status === 'error' ? 'common.retry' : 'architect.prepare')}</Button>}</div>
    </li>)}</ol></section>
}

export function OpenUnit({ to, unit }) {
  const { t } = useTranslation()
  return <Button to={to} aria-label={t('architect.openUnit', { title: unit.outline.title })}>{t(unit.completed ? 'architect.reviewLesson' : unit.done ? 'architect.continue' : 'architect.open')}<ArrowUpRight size={16} aria-hidden="true" /></Button>
}
