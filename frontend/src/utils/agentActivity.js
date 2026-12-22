export const agentTerminal = status => ['succeeded', 'failed', 'cancelled'].includes(status)

export function mergeAgentEvents(previous, incoming) {
  return [...new Map([...previous, ...incoming].map(event => [event.sequence, event])).values()]
    .sort((a, b) => a.sequence - b.sequence)
}

// One sequential poll chain. Every callback is fenced even when transport ignores abort.
export function watchAgent(client, id, { generation, getGeneration, update, failed,
  schedule = setTimeout, unschedule = clearTimeout }) {
  const controller = new AbortController()
  let timer, events = [], after = 0, failures = 0
  const current = () => !controller.signal.aborted && generation === getGeneration()
  async function poll() {
    if (!current()) return
    try {
      const run = (await client.get(`/agents/runs/${id}/`, { signal: controller.signal })).data
      if (!current()) return
      const page = (await client.get(`/agents/runs/${id}/events/?after=${after}`, { signal: controller.signal })).data
      if (!current()) return
      events = mergeAgentEvents(events, page.events)
      after = Math.max(after, page.next)
      failures = 0
      update(run, events)
      if (!agentTerminal(run.status) || after < run.sequence) timer = schedule(poll, after < run.sequence ? 0 : 1500)
    } catch (error) {
      if (!current()) return
      failed(error)
      if ([401, 403, 404].includes(error.response?.status)) return
      failures += 1
      if (failures < 4) timer = schedule(poll, Math.min(12000, 1500 * 2 ** failures))
    }
  }
  poll()
  return () => { controller.abort(); unschedule(timer) }
}
