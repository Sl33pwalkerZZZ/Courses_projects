// Canonical editable shape; select values compare identically before/after API reads.
export function courseMetadataDraft(course = {}) {
  return {
    title: course.title || '', description: course.description || '',
    direction: String(course.direction?.id ?? course.direction ?? ''),
    level: course.level || 'beginner', enrollment_mode: course.enrollment_mode || 'approval',
    language: course.language || course.content_language || 'ru',
  }
}
export function courseMetadataEqual(a, b) {
  return JSON.stringify(courseMetadataDraft(a)) === JSON.stringify(courseMetadataDraft(b))
}
export function acknowledgeCourseSave(current, submitted, response) {
  const baseline = courseMetadataDraft(response)
  return { baseline, form: courseMetadataEqual(current, submitted) ? baseline : current }
}
