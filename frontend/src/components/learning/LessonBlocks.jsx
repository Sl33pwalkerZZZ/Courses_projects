import { useId, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { ExternalLink } from 'lucide-react'
import api from '../../api'
import Button from '../ui/Button'
import { useLearningAction } from '../../hooks/useLearning'
import { createIntent } from '../../utils/learning'
import { LearningError } from './LearningShared'

export function CodeBlock({ code, language }) {
  const { t } = useTranslation()
  if (!code) return null
  return <figure className="arch-code"><pre tabIndex={0} aria-label={t('architect.code')}><code>{code}</code></pre>
    <figcaption>{language && `${language} · `}{t('architect.codeNotRun')}</figcaption></figure>
}

// Models mark code with backticks. Only these two marks become elements; everything else stays text.
export function Inline({ text }) {
  const parts = (text || '').split(/(`[^`\n]+`|\*\*[^\s*](?:[^*\n]*[^\s*])?\*\*)/)
  return parts.map((part, index) => index % 2 === 0 || (part[0] === '*' && (/[\w*]$/.test(parts[index - 1]) || /^[\w*]/.test(parts[index + 1]))) ? part
    : part[0] === '`' ? <code key={index} className="arch-inline-code">{part.slice(1, -1)}</code> : <strong key={index}>{part.slice(2, -2)}</strong>)
}

export function Paragraphs({ text }) {
  return (text || '').split(/\n{2,}/).filter(Boolean).map((part, index) => <p key={index}><Inline text={part} /></p>)
}

function useAttempt({ block, submitUrl, version, suggestion, onResult }) {
  const action = useLearningAction()
  const intent = useRef(null)
  async function submit(answer) {
    intent.current ??= createIntent()
    const body = { block_id: block.id, version, answer, ...(suggestion ? { suggestion } : {}) }
    const data = await action.run('answer', signal => api.post(submitUrl, { ...body, submission_id: intent.current.key(body) }, { signal }))
    if (data) { intent.current.done(); onResult(data) }
  }
  return { action, submit }
}

export function QuizBlock({ block, result, submitUrl, version, suggestion, onResult, onHelp, helpBusy }) {
  const { t } = useTranslation()
  const name = useId()
  const [chosen, setChosen] = useState(result?.answer.choices || [])
  const [text, setText] = useState(result?.answer.text || '')
  const { action, submit } = useAttempt({ block, submitUrl, version, suggestion, onResult })
  const short = block.question_type === 'short'
  const answered = short ? text.trim() : chosen.length
  const same = result && (short ? result.answer.text === text.trim() : JSON.stringify([...result.answer.choices].sort()) === JSON.stringify([...chosen].sort()))
  function toggle(id, checked) {
    setChosen(previous => block.question_type === 'single' ? [id] : checked ? [...previous, id] : previous.filter(item => item !== id))
  }
  return <form className="arch-quiz" aria-busy={Boolean(action.busy)} onSubmit={event => { event.preventDefault(); if (answered && submitUrl) submit(short ? { text: text.trim() } : { choices: [...chosen].sort() }) }}>
    <fieldset disabled={!submitUrl}><legend><Inline text={block.text} /></legend>
      {block.question_type === 'multiple' && <p className="arch-muted">{t('architect.chooseSeveral')}</p>}
      {short ? <label className="arch-short">{t('architect.yourAnswer')}<input value={text} maxLength={200} onChange={event => setText(event.target.value)} autoComplete="off" /></label>
        : block.choices.map(choice => <label key={choice.id} className="arch-choice"><input type={block.question_type === 'single' ? 'radio' : 'checkbox'} name={name}
          checked={chosen.includes(choice.id)} onChange={event => toggle(choice.id, event.target.checked)} /><span><Inline text={choice.text} /></span></label>)}</fieldset>
    <div aria-live="polite">{result && <div className={`v2-notice v2-notice--${result.is_correct ? 'success' : 'warning'}`}>
      <p><strong>{t(result.is_correct ? 'architect.correct' : 'architect.wrong')}</strong> {result.explanation ? <Inline text={result.explanation} /> : !result.is_correct && t('architect.tryAgain')}</p></div>}</div>
    <LearningError error={action.error} />
    {submitUrl && <div className="arch-actions"><Button type="submit" variant={result?.is_correct ? 'secondary' : 'primary'} disabled={Boolean(action.busy) || !answered || Boolean(same)}>{t(action.busy ? 'architect.checking' : 'architect.check')}</Button>
      {result && result.is_correct === false && onHelp && <Button variant="secondary" disabled={helpBusy} onClick={() => onHelp(result.id)}>{t('architect.askHelp')}</Button>}</div>}
  </form>
}

function PracticeBlock({ block, result, submitUrl, version, onResult, onHelp, helpBusy }) {
  const { t } = useTranslation()
  const id = useId()
  const [steps, setSteps] = useState(result?.answer.steps || [])
  const [text, setText] = useState(result?.answer.text || '')
  const { action, submit } = useAttempt({ block, submitUrl, version, onResult })
  const same = result && result.answer.text === text.trim() && JSON.stringify(result.answer.steps) === JSON.stringify(steps)
  return <form className="arch-practice" aria-busy={Boolean(action.busy)} onSubmit={event => { event.preventDefault(); if (submitUrl) submit({ text: text.trim(), steps }) }}>
    <Paragraphs text={block.text} />
    <fieldset disabled={!submitUrl}><legend>{t('architect.steps')}</legend><ol>{block.steps.map((step, index) => <li key={index}><label className="arch-choice">
      <input type="checkbox" checked={steps.includes(index)} onChange={event => setSteps(previous => event.target.checked ? [...previous, index].sort((a, b) => a - b) : previous.filter(item => item !== index))} /><span><Inline text={step} /></span></label></li>)}</ol></fieldset>
    {submitUrl && <><div className="arch-field"><label htmlFor={id}>{t('architect.report')}</label><textarea id={id} rows={5} minLength={10} maxLength={5000} required value={text} onChange={event => setText(event.target.value)} aria-describedby={`${id}-hint`} />
      <small id={`${id}-hint`}>{t('architect.reportHint')}</small></div>
    <div aria-live="polite">{result && <p className="v2-notice v2-notice--info">{t('architect.practiceSaved')}</p>}</div>
    <LearningError error={action.error} />
    <div className="arch-actions"><Button type="submit" disabled={Boolean(action.busy) || text.trim().length < 10 || Boolean(same)}>{t(action.busy ? 'architect.saving' : 'architect.savePractice')}</Button>
      {result && onHelp && <Button variant="secondary" disabled={helpBusy} onClick={() => onHelp(result.id)}>{t('architect.askFeedback')}</Button>}</div></>}
  </form>
}

export default function LessonBlocks({ blocks, sources, attempts = {}, submitUrl, version, onResult, onHelp, helpBusy }) {
  const { t } = useTranslation()
  return blocks.map(block => {
    const source = sources?.find(item => item.id === block.source_id)
    const shared = { block, submitUrl, version, onResult, onHelp, helpBusy, result: attempts[block.id] }
    return <section key={`${version}-${block.id}`} id={`block-${block.id}`} className={`arch-block arch-block--${block.type}`} aria-label={block.title || t(`architect.block.${block.type}`)} data-block={block.id}>
      {block.type !== 'code_example' && <p className="arch-block-kind">{t(`architect.block.${block.type}`)}</p>}
      {block.title && <h2><Inline text={block.title} /></h2>}
      {block.type === 'quiz' ? <QuizBlock {...shared} /> : block.type === 'practice' ? <PracticeBlock {...shared} />
        : block.type === 'resource' ? <p><Inline text={block.text} /> {source?.url && <a href={source.url} target="_blank" rel="noopener noreferrer">{source.title}<ExternalLink size={14} aria-hidden="true" /><span className="sr-only"> {t('architect.newTab')}</span></a>}</p>
          : <><Paragraphs text={block.text} /><CodeBlock code={block.code} language={block.code_language} /></>}
    </section>
  })
}
