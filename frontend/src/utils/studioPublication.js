// Presentation only. Server requirements, fingerprint and permissions remain authoritative.
export const publicationKeys = ['title', 'description', 'curriculum', 'lesson_content', 'assessment', 'source_reviewed', 'assessment_reviewed']
export function publicationReadiness(data, confirmations = {}) {
  const raw = data?.requirements
  const complete = Array.isArray(raw) && publicationKeys.every(key => raw.filter(item => item?.key === key && typeof item.met === 'boolean').length === 1) && raw.length === publicationKeys.length
  const pending = data?.requests?.some(item => item.status === 'pending') === true
  // A pending request necessarily acknowledged assessment. The existing API reuses
  // that acknowledgement only while its fingerprint matches the current course.
  const stale = complete && pending && raw.find(item => item.key === 'assessment_reviewed').met === false
  const requirements = (Array.isArray(raw) ? raw : []).map(item => ({ ...item, met: item.key === 'assessment_reviewed' && !pending && !data?.is_published ? confirmations.assessment_reviewed === true : item.met === true || (!pending && !data?.is_published && confirmations[item.key] === true) }))
  const ready = complete && requirements.every(item => item.met)
  return { complete, pending, stale, ready, requirements, status: data?.is_published ? 'published' : pending ? 'pending' : data?.requests?.[0]?.status === 'rejected' ? 'rejected' : 'draft' }
}
export function publicationDestination(course, key) {
  const destination = { title: 'edit', description: 'edit', curriculum: 'curriculum', lesson_content: 'curriculum', assessment: 'assessment', source_reviewed: 'curriculum', assessment_reviewed: 'assessment' }[key]
  if (!destination) return null
  const base = `/instructor/courses/${course.id}/${destination}`
  if (key !== 'assessment') return base
  const lessons = (course.modules || []).flatMap(module => module.lessons || [])
  const quizzes = lessons.filter(lesson => lesson.quiz)
  // No guessed lesson: one existing quiz is the unique failing quiz when the
  // assessment gate fails; without quizzes only a single lesson is unambiguous.
  const candidate = quizzes.length === 1 ? quizzes[0] : quizzes.length === 0 && lessons.length === 1 ? lessons[0] : null
  return candidate ? `${base}?lesson=${encodeURIComponent(candidate.id)}` : base
}
export function selectedAssessmentLesson(course, params) {
  const values = params.getAll('lesson')
  if (!values.length || values.length === 1 && values[0] === '') return { lesson: '', invalid: false }
  const matches = (course.modules || []).flatMap(module => module.lessons || []).filter(lesson => String(lesson.id) === values[0])
  return values.length === 1 && matches.length === 1 ? { lesson: values[0], invalid: false } : { lesson: '', invalid: true }
}
