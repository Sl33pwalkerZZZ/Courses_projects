import { useRef, useState } from 'react'
import { courseMetadataDraft, courseMetadataEqual, acknowledgeCourseSave } from '../../utils/studioCourseDraft'

// CourseSettings is keyed by course ID; same-course refreshes must not reset drafts.
export function useCourseMetadataDraft(initial) {
  const [form, updateForm] = useState(() => courseMetadataDraft(initial))
  const [baseline, setBaseline] = useState(form)
  const current = useRef(form)
  const setForm = update => {
    current.current = typeof update === 'function' ? update(current.current) : update
    updateForm(current.current)
  }
  const acceptSave = (submitted, response) => {
    const next = acknowledgeCourseSave(current.current, submitted, response)
    setBaseline(next.baseline)
    setForm(next.form)
  }
  return { form, setForm, acceptSave, dirty: !courseMetadataEqual(form, baseline) }
}
