// Independent resources, scoped to one mounted authenticated session.
export function loadProfile(client, { onAccount, onEnrollments, getGeneration }) {
  const generation = getGeneration()
  let active = true
  const resources = {
    account: { path: '/auth/me/', publish: onAccount, state: { data: null }, flight: null },
    enrollments: { path: '/my/enrollments/', publish: onEnrollments, state: { data: null }, flight: null },
  }
  const current = () => active && getGeneration() === generation
  function read(name) {
    const resource = resources[name]
    if (!current()) return Promise.resolve()
    if (resource.flight) return resource.flight.promise
    const controller = new AbortController()
    const flight = { controller, promise: null }
    resource.flight = flight
    resource.state = { ...resource.state, loading: true, error: null }
    resource.publish(resource.state)
    flight.promise = Promise.resolve().then(() => {
      if (!current()) return
      return client.get(resource.path, { signal: controller.signal })
    }).then(response => {
      if (!current() || controller.signal.aborted) return
      resource.state = { data: response.data, loading: false, error: null }
      resource.publish(resource.state)
    }).catch(error => {
      if (!current() || controller.signal.aborted) return
      const denied = [401, 403].includes(error?.response?.status)
      resource.state = { data: denied ? null : resource.state.data, loading: false, error }
      resource.publish(resource.state)
    }).finally(() => {
      if (resource.flight === flight) resource.flight = null
    })
    return flight.promise
  }
  const retryAccount = () => read('account')
  const retryEnrollments = () => read('enrollments')
  const ready = Promise.allSettled([retryAccount(), retryEnrollments()])
  return { ready, retryAccount, retryEnrollments, dispose() {
    active = false
    Object.values(resources).forEach(resource => resource.flight?.controller.abort())
  } }
}

export function profileAccessError(error) {
  return [401, 403].includes(error?.response?.status)
}
