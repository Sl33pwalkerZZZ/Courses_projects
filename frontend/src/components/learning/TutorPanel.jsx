import { useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import api from '../../api'
import Button from '../ui/Button'
import { createIntent } from '../../utils/learning'
import { Field, LearningError, RunProgress, SourceList } from './LearningShared'
import { CodeBlock, Inline, Paragraphs, QuizBlock } from './LessonBlocks'

// The Tutor's persisted actions. It never grades, and path changes wait for the learner's decision.
export default function TutorPanel({ planUrl, mode, suggestions, run, failure, submitUrl, version, action, onAsk, onSettled, onResult, onMode }) {
  const { t } = useTranslation()
  const [message, setMessage] = useState('')
  const intent = useRef(null)
  const [results, setResults] = useState({})
  function ask(event) {
    event.preventDefault()
    intent.current ??= createIntent()
    onAsk({ message: message.trim() }, intent.current.key(message.trim())).then(done => { if (done) { intent.current.done(); setMessage('') } })
  }
  const setMode = event => { const value = event.target.value; action.run('mode', signal => api.patch(planUrl, { tutor_mode: value }, { signal })).then(data => data && onMode(data.tutor_mode)) }
  return <aside className="arch-tutor" aria-labelledby="tutor-title"><h2 id="tutor-title">{t('architect.tutor.title')}</h2>
    <p className="arch-muted">{t('architect.tutor.limits')}</p>
    <Field label={t('architect.tutor.mode')} hint={t(`architect.tutor.modeText.${mode}`)} value={mode} onChange={setMode} disabled={action.busy === 'mode'} options={['off', 'suggest', 'auto'].map(value => [value, t(`architect.tutor.modes.${value}`)])} />
    <div role="log" aria-label={t('architect.tutor.history')} aria-live="polite" aria-relevant="additions">{suggestions.map(item => <article key={item.id} className="arch-suggestion"><p className="arch-block-kind">{t(`architect.tutor.kind.${item.kind}`)} · {t(`architect.origin.${item.origin}`)}</p>
      {item.content.title && <h3><Inline text={item.content.title} /></h3>}
      <Paragraphs text={item.content.text} />
      <CodeBlock code={item.content.code} />
      {item.content.block && <QuizBlock block={item.content.block} suggestion={item.id} version={version} submitUrl={submitUrl} result={results[item.id] || item.result} onResult={result => { setResults(previous => ({ ...previous, [item.id]: result })); onResult(result) }} />}
      {item.kind === 'review' && <Link to={`${planPath(planUrl)}/units/${item.content.unit_key}`}>{t('architect.tutor.openReview')}</Link>}
      {item.kind === 'path_change' && <Link to={planPath(planUrl)}>{t('architect.tutor.openChange')}</Link>}
      <SourceList sources={item.sources} /></article>)}</div>
    {run ? <RunProgress key={run} runId={run} title={t('architect.tutor.working')} onSettled={onSettled} />
      : <form className="arch-form" onSubmit={ask}><Field multiline label={t('architect.tutor.question')} hint={t('architect.tutor.questionHint')} maxLength={800} value={message} onChange={event => setMessage(event.target.value)} />
        {failure && <p className="error" role="alert">{t(`architect.runErrors.${failure}`, { defaultValue: t('architect.runErrors.default') })} <code>{failure}</code></p>}
        <LearningError error={action.error} />
        <Button type="submit" variant="secondary" disabled={Boolean(action.busy)}>{t(message.trim() ? 'architect.tutor.ask' : 'architect.tutor.next')}</Button></form>}
  </aside>
}

function planPath(url) { return `/learn/${url.split('/').at(-2)}` }
