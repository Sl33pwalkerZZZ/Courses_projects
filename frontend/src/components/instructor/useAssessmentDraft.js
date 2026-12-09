import { useContext, useId, useLayoutEffect, useRef, useState } from 'react'
import { DraftReports } from './studioDraftContext'
import { assessmentEqual, acknowledgeAssessmentSave } from '../../utils/studioAssessmentDraft'

export function useReportStudioDraft(unsafe) {
  const report = useContext(DraftReports), id = useId()
  useLayoutEffect(() => {
    report?.(id, unsafe)
    return () => report?.(id, false)
  }, [report, id, unsafe])
}

export function useAssessmentDraft(initial, shape) {
  const [form, updateForm] = useState(() => shape(initial))
  const [baseline, setBaseline] = useState(form)
  const current = useRef(form)
  const setForm = update => {
    current.current = typeof update === 'function' ? update(current.current) : update
    updateForm(current.current)
  }
  const acceptSave = (submitted, response) => {
    const next = acknowledgeAssessmentSave(current.current, submitted, response, shape)
    setBaseline(next.baseline)
    setForm(next.form)
  }
  return { form, setForm, acceptSave, dirty: !assessmentEqual(form, baseline) }
}
