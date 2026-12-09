import { Circle, CircleCheck, CircleDot, CircleAlert, LoaderCircle } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { studioSaveState } from '../../utils/studioSaveFeedback'
import './studio-feedback.css'

// Presentation only: the editor's acknowledged baseline remains authoritative.
export default function SaveStatus({ busy, dirty, error, saved, cleanKey, dirtyKey }) {
  const { t } = useTranslation()
  const state = studioSaveState({ busy, dirty, error, saved })
  const Icon = { clean: Circle, dirty: CircleDot, saving: LoaderCircle, saved: CircleCheck, error: CircleAlert }[state]
  const label = { clean: cleanKey, dirty: dirtyKey, saving: 'instructorStudio.saving', saved: 'studioFeedback.saved', error: 'studioFeedback.notSaved' }[state]
  return <p className="studio-editor-state studio-save-status" data-state={state} role="status" aria-live={state === 'error' ? 'off' : 'polite'} aria-atomic="true">
    <span className="studio-save-mark" key={state} aria-hidden="true"><Icon size={18} /></span><span>{t(label)}</span>
  </p>
}
