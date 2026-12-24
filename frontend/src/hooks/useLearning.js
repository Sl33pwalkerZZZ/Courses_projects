import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from 'react'
import api, { getAuthSession } from '../api'
import { useAuthSession } from './useAuth'
import { agentTerminal, watchAgent } from '../utils/agentActivity'
import { learningError, STUDENT_BASE } from '../utils/learning'

// The generator may be off or open to staff only: ask once per session. A guest gets 404 in both cases.
const UNKNOWN = Object.freeze({ generation: null, state: 'unknown' })
const listeners = new Set()
let status = UNKNOWN
let probing = null
function publish(next) { status = next; listeners.forEach(listener => listener()) }
function subscribe(listener) { listeners.add(listener); return () => listeners.delete(listener) }
function probe(generation, authenticated) {
  if (status.generation === generation || probing === generation) return
  probing = generation
  const answer = authenticated ? api.get(STUDENT_BASE).then(() => 200, error => error.response?.status)
    : fetch(api.defaults.baseURL + STUDENT_BASE, { credentials: 'omit' }).then(response => response.status, () => null)
  answer.then(code => code === 200 ? 'available' : code === 404 ? 'unavailable' : null).then(state => {
    if (probing === generation) probing = null
    if (state && getAuthSession().generation === generation) publish({ generation, state })
  })
}

export function useLearningStatus() {
  const { authenticated, generation } = useAuthSession()
  const value = useSyncExternalStore(subscribe, () => status, () => UNKNOWN)
  useEffect(() => { probe(generation, authenticated) }, [authenticated, generation])
  return value.generation === generation ? value.state : 'unknown'
}

export function useLearningResource(path) {
  const { generation } = useAuthSession()
  const [state, setState] = useState({ path: null, data: null, error: null })
  const [revision, setRevision] = useState(0)
  useEffect(() => {
    const controller = new AbortController()
    api.get(path, { signal: controller.signal }).then(({ data }) => {
      if (!controller.signal.aborted) setState({ path, generation, data, error: null })
    }).catch(error => {
      if (controller.signal.aborted || getAuthSession().generation !== generation) return
      // A failed refresh keeps the last confirmed data of the same resource.
      setState(previous => ({ path, generation, error: learningError(error), data: previous.path === path && previous.generation === generation ? previous.data : null }))
    })
    return () => controller.abort()
  }, [path, revision, generation])
  const current = state.path === path && state.generation === generation
  return {
    data: current ? state.data : null, error: current ? state.error : null, loading: !current,
    reload: useCallback(() => setRevision(value => value + 1), []),
    replace: useCallback(data => setState({ path, generation, data, error: null }), [path, generation]),
  }
}

export function useLearningAction() {
  const [state, setState] = useState({ busy: '', error: null })
  const flight = useRef(null)
  useEffect(() => () => { flight.current?.abort(); flight.current = null }, [])
  async function run(name, work) {
    if (flight.current) return null
    const controller = new AbortController()
    const generation = getAuthSession().generation
    flight.current = controller
    setState({ busy: name, error: null })
    const active = () => !controller.signal.aborted && getAuthSession().generation === generation
    try {
      const { data } = await work(controller.signal)
      if (!active()) return null
      setState({ busy: '', error: null })
      return data
    } catch (error) {
      if (active()) setState({ busy: '', error: { ...learningError(error), action: name } })
      return null
    } finally {
      if (flight.current === controller) flight.current = null
    }
  }
  return { ...state, run }
}

export function useAgentRun(id, onSettled) {
  const { generation } = useAuthSession()
  const [state, setState] = useState({ id: null, run: null, events: [], error: null })
  const [attempt, setAttempt] = useState(0)
  const settled = useRef(onSettled)
  useEffect(() => { settled.current = onSettled })
  useEffect(() => {
    if (!id) return
    let finished = false
    return watchAgent(api, id, {
      generation, getGeneration: () => getAuthSession().generation,
      update: (run, events) => {
        setState({ id, run, events, error: null })
        if (!finished && agentTerminal(run.status)) { finished = true; settled.current?.(run) }
      },
      failed: error => setState(previous => ({ id, run: previous.id === id ? previous.run : null, events: previous.id === id ? previous.events : [], error: learningError(error) })),
    })
  }, [id, generation, attempt])
  const current = state.id === id ? state : { run: null, events: [], error: null }
  return { ...current, retry: () => setAttempt(value => value + 1) }
}
