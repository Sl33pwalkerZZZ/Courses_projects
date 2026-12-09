import { useCallback, useRef, useState } from 'react'
import { useStudioDraftGuard } from './useLessonDraft'
import { DraftReports } from './studioDraftContext'

// Exactly one router/POP/beforeunload guard per screen, including local selection.
export function StudioDraftScope({ children, confirmationKey = 'studioAssessment.discard' }) {
  const entries = useRef(new Map())
  const [unsafe, setUnsafe] = useState(false)
  const report = useCallback((id, value) => {
    if (value) entries.current.set(id, true)
    else entries.current.delete(id)
    setUnsafe(entries.current.size > 0)
  }, [])
  const confirmLeave = useStudioDraftGuard(unsafe, confirmationKey)
  return <DraftReports.Provider value={report}>{children(confirmLeave)}</DraftReports.Provider>
}
