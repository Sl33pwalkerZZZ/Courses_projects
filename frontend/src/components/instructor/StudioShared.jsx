import { useId } from 'react'
import { useTranslation } from 'react-i18next'
import Button from '../ui/Button'
import './studio-feedback.css'

export function ResourceState({ resource, children }) {
  const { t } = useTranslation()
  const hasData = resource.data !== null && resource.data !== undefined
  if (resource.loading && !hasData) return <p role="status">{t('common.loading')}</p>
  const error = resource.error && <div role="alert"><p>{resource.error}</p><Button variant="secondary" onClick={resource.reload}>{t('common.retry')}</Button></div>
  if (resource.error && !hasData) return error
  return <>{error}{resource.refreshing && <p role="status">{t('instructorStudio.refreshingWorkspace')}</p>}{children(resource.data)}</>
}
export function Field({ label, children, hint }) {
  const id = useId()
  return <div className="instructor-field"><label htmlFor={id}>{label}</label>{typeof children === 'function' ? children(id, hint ? `${id}-hint` : undefined) : children}{hint && <small id={`${id}-hint`}>{hint}</small>}</div>
}
export function Input({ label, multiline = false, hint, 'aria-describedby': describedBy, ...props }) {
  return <Field label={label} hint={hint}>{(id, hintId) => {
    const description = [...new Set([describedBy, hintId].filter(Boolean).join(' ').split(/\s+/).filter(Boolean))].join(' ') || undefined
    return multiline ? <textarea id={id} rows={5} {...props} aria-describedby={description} /> : <input id={id} {...props} aria-describedby={description} />
  }}</Field>
}
export function Select({ label, options, ...props }) {
  return <Field label={label}>{id => <select id={id} {...props}>{options.map(item => <option key={item.value} value={item.value}>{item.label}</option>)}</select>}</Field>
}
export function Notice({ error, message }) {
  return <>{error && <p className="instructor-error studio-action-notice" role="alert">{error}</p>}{message && <p role="status" className="instructor-success studio-action-notice">{message}</p>}</>
}
