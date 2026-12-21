// Login may return only to a course overview, never to an arbitrary URL.
export function safeCourseReturn(value) {
  if (typeof value !== 'string' || !/^\/courses\/[^/?#]+$/.test(value)) return '/'
  let slug
  try { slug = decodeURIComponent(value.slice('/courses/'.length)) } catch { return '/' }
  if (!slug || /[^a-zA-Z0-9_-]/.test(slug)) return '/'
  return `/courses/${slug}`
}

export function loginForCourse(slug) {
  const destination = safeCourseReturn(`/courses/${slug}`)
  return destination === '/' ? '/login' : `/login?${new URLSearchParams({ returnTo: destination })}`
}
