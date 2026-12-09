// Editable payload only: server IDs/locks/order metadata are not author input.
export function quizDraft(initial) {
  return { title: initial?.title || '', instructions: initial?.instructions || '', passing_percentage: initial?.passing_percentage ?? 70,
    questions: (initial?.questions || []).map(q => ({ text: q.text || '', type: q.type || 'single', explanation: q.explanation || '', choices: (q.choices || []).map(c => ({ text: c.text || '', is_correct: Boolean(c.is_correct) })) })) }
}
export function assignmentDraft(initial) {
  return { type: initial?.type || 'text', description: initial?.description || '', learning_activity: initial?.learning_activity || '' }
}
export function assessmentEqual(a, b) {
  const normalize = value => {
    if (Array.isArray(value)) return value.map(normalize)
    if (value && typeof value === 'object') return Object.fromEntries(Object.entries(value).map(([key, v]) => [key, key === 'passing_percentage' && String(v).trim() !== '' && Number.isFinite(Number(v)) ? Number(v) : normalize(v)]))
    return typeof value === 'string' ? value.trim() : value
  }
  return JSON.stringify(normalize(a)) === JSON.stringify(normalize(b))
}
export function acknowledgeAssessmentSave(current, submitted, response, shape) {
  const baseline = shape(response)
  return { baseline, form: assessmentEqual(current, submitted) ? baseline : current }
}
// A successful review is authoritative even when the following list refresh fails.
// Never add a record the current authorized list did not return, or replace a newer revision.
export function acknowledgedReview(row, decision) {
  return decision?.id === row.id && decision.status !== 'draft' && Number.isInteger(decision.revision) && decision.revision > row.revision ? decision : row
}
