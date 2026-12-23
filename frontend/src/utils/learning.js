// Pure helpers of the personal learning and course generator screens.
export const STUDENT_BASE = '/learning/paths/'
export const STUDIO_BASE = '/studio/ai-courses/'

const KNOWN = new Set(['provider_off', 'run_active', 'run_quota', 'run_conflict', 'idempotency_conflict', 'plan_limit', 'revision_changed',
  'approval_mismatch', 'approval_expired', 'plan_not_confirmed', 'already_confirmed', 'already_imported', 'nothing_to_prepare',
  'unit_not_ready', 'unit_changed', 'unit_incomplete', 'attempt_limit', 'answer_invalid', 'schema_invalid', 'quality_low',
  'sources_unknown', 'draft_changed', 'units_not_ready', 'import_conflict'])

export function learningError(error) {
  const code = error?.response?.data?.error
  const status = error?.response?.status
  return {
    code: KNOWN.has(code) ? code : !error?.response ? 'network' : [401, 403].includes(status) ? 'access'
      : status === 404 ? 'missing' : status === 429 ? 'run_quota' : status === 400 ? 'invalid' : 'server',
    details: Array.isArray(error?.response?.data?.details) ? error.response.data.details : [],
    status,
  }
}

const STOP = new Set(('а без в во для до и из или как к мне мой на не но о об от по под с со так то у хочу хотим чтобы что это я день дня минут '
  + 'час часа изучить изучать научиться учиться освоить понять курс курсы урок уроки занятие занятия создай создать программу нуля нуль '
  + 'начинающих основы основам мен үшін және туралы бойынша қалаймын оқу үйрену үйренгім келеді күніне нөлден бастап негіздері '
  + 'a an and at basics beginner beginners course courses create day for from hour how i in is learn lesson lessons me minutes my of on per '
  + 'scratch start study the to want with you').split(' '))
const words = text => (text || '').toLowerCase().replaceAll('ё', 'е').match(/[\p{L}\p{N}]+/gu) || []

export function sameWord(a, b) {
  if (a === b) return true
  const shortest = Math.min(a.length, b.length)
  if (shortest < 4) return false
  const need = shortest <= 5 ? 4 : Math.max(5, shortest - 2)
  return a.slice(0, need) === b.slice(0, need)
}

// Instant hint from the already loaded public catalog. The agent repeats the search on the server.
export function matchCourses(courses, goal, limit = 3) {
  const terms = [...new Set(words(goal).filter(word => word.length > 1 && !STOP.has(word) && !/^\d+$/.test(word)))]
  if (!terms.length) return []
  return (courses || []).map(course => {
    const title = words(course.title), body = words(course.description)
    const score = terms.reduce((sum, term) => sum + (title.some(word => sameWord(term, word)) ? 3
      : body.some(word => sameWord(term, word)) ? 1 : 0), 0)
    return { course, score }
  }).filter(row => row.score >= Math.min(3, 2 * terms.length)).sort((a, b) => b.score - a.score).slice(0, limit).map(row => row.course)
}

// Tool calls with their outcome and duration; built only from persisted server events.
export function runSteps(events) {
  const steps = []
  for (const event of events) {
    const at = Date.parse(event.created_at)
    if (event.kind === 'tool.started') steps.push({ sequence: event.sequence, tool: event.data.tool, state: 'active', at })
    else if (['tool.completed', 'tool.rejected'].includes(event.kind)) {
      const step = steps.findLast(item => item.tool === event.data.tool && item.state === 'active')
      if (step) Object.assign(step, { state: event.kind === 'tool.completed' ? 'done' : 'corrected', items: event.data.items,
        code: event.data.code, seconds: Number.isFinite(at - step.at) ? Math.max(0, (at - step.at) / 1000) : null })
    } else if (['approval.requested', 'artifact.saved', 'model.waiting', 'model.retried'].includes(event.kind)) {
      steps.push({ sequence: event.sequence, kind: event.kind, state: 'done', seconds: event.kind === 'model.waiting' ? event.data.items : null })
    }
  }
  return steps
}

// Generator runs store an instruction for the model; people see only its subject.
export function runTitle({ goal, task }) {
  return !task || task === 'chat' ? goal : goal.split(': ').slice(1).join(': ')
}

export function runSeconds(events) {
  const times = events.map(event => Date.parse(event.created_at)).filter(Number.isFinite)
  return times.length > 1 ? Math.round((Math.max(...times) - Math.min(...times)) / 1000) : 0
}

export function curriculumForm(content) {
  return { title: content.title, description: content.description, objectives: content.objectives.join('\n'),
    questions: content.questions, warnings: content.warnings,
    units: content.units.map(unit => ({ ...unit, id: unit.key, objectives: unit.objectives.join('\n') })) }
}

const lines = value => value.split('\n').map(line => line.trim()).filter(Boolean)
export function curriculumSubmission(form) {
  return { keys: form.units.map(unit => unit.key || null), curriculum: {
    title: form.title.trim(), description: form.description.trim(), objectives: lines(form.objectives), questions: form.questions, warnings: form.warnings,
    units: form.units.map(unit => ({ title: unit.title.trim(), summary: unit.summary.trim(), objectives: lines(unit.objectives),
      minutes: Number(unit.minutes), practice: unit.practice, module: unit.module || '', source_ids: unit.source_ids || [] })),
  } }
}

// Author form -> the public block shape rendered to a student. The key is not part of the result.
export function previewBlocks(content) {
  return content.blocks.map((block, index) => ({ ...block, id: `p${index}`,
    choices: block.choices?.map((choice, position) => ({ id: 'abcdef'[position], text: choice.text })) }))
}

export function newKey() { return crypto.randomUUID() }

// The same intent keeps its key across retries; a changed intent gets a new one.
export function createIntent(make = newKey) {
  let current = null
  return {
    key(value) {
      const signature = JSON.stringify(value)
      if (current?.signature !== signature) current = { signature, key: make() }
      return current.key
    },
    done() { current = null },
  }
}
