import assert from 'node:assert/strict'
import { test, before, after } from 'node:test'
import { readFile } from 'node:fs/promises'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { I18nextProvider } from 'react-i18next'
import { createInstance } from 'i18next'
import { MemoryRouter } from 'react-router-dom'
import { createTestServer } from './helpers/vite.mjs'
import { agentTerminal, mergeAgentEvents, watchAgent } from '../src/utils/agentActivity.js'

const flush = () => new Promise(resolve => setImmediate(resolve))
test('events deduplicate and order independently of arrival order', () => {
  assert.deepEqual(mergeAgentEvents([{ sequence: 2 }, { sequence: 1 }], [{ sequence: 2 }, { sequence: 3 }]).map(x => x.sequence), [1, 2, 3])
  for (const status of ['succeeded', 'failed', 'cancelled']) assert.ok(agentTerminal(status))
  assert.equal(agentTerminal('running'), false)
})

test('incremental polling stops at terminal state with complete events', async () => {
  const calls = [], scheduled = [], updates = []
  let step = 0
  const client = { get: async url => {
    calls.push(url)
    return { data: url.includes('events') ? { events: [{ sequence: ++step }], next: step }
      : { status: step ? 'succeeded' : 'running', sequence: step + 1 } }
  } }
  const stop = watchAgent(client, 'run', { generation: 1, getGeneration: () => 1,
    update: (...args) => updates.push(args), failed: assert.fail, schedule: callback => scheduled.push(callback), unschedule() {} })
  await flush()
  assert.equal(scheduled.length, 1)
  scheduled.shift()(); await flush()
  assert.equal(scheduled.length, 0)
  assert.deepEqual(calls, ['/agents/runs/run/', '/agents/runs/run/events/?after=0', '/agents/runs/run/', '/agents/runs/run/events/?after=1'])
  assert.equal(updates.at(-1)[1].length, 2); stop()
})

for (const mode of ['account-switch', 'unmount']) test(`late responses ignored after ${mode}`, async () => {
  let resolve, generation = 1, updates = 0, requests = 0
  const stop = watchAgent({ get: () => { requests++; return new Promise(done => { resolve = done }) } }, 'run', {
    generation: 1, getGeneration: () => generation, update: () => updates++, failed: assert.fail,
  })
  if (mode === 'account-switch') generation = 2
  else stop()
  resolve({ data: { status: 'running', sequence: 1 } }); await flush()
  assert.equal(updates, 0); assert.equal(requests, 1); stop()
})

for (const status of [401, 403, 404]) test(`HTTP ${status} does not retry indefinitely`, async () => {
  let errors = 0, scheduled = 0
  const stop = watchAgent({ get: async () => { throw { response: { status } } } }, 'run', {
    generation: 1, getGeneration: () => 1, update: assert.fail, failed: () => errors++, schedule: () => scheduled++, unschedule() {},
  })
  await flush(); assert.equal(errors, 1); assert.equal(scheduled, 0); stop()
})

test('temporary failures back off and stop after four attempts; no overlap', async () => {
  const queue = [], delays = []; let calls = 0
  const stop = watchAgent({ get: async () => { calls++; throw Error('offline') } }, 'run', {
    generation: 1, getGeneration: () => 1, update: assert.fail, failed() {},
    schedule: (callback, delay) => { queue.push(callback); delays.push(delay) }, unschedule() {},
  })
  await flush()
  while (queue.length) { queue.shift()(); await flush() }
  assert.equal(calls, 4); assert.deepEqual(delays, [3000, 6000, 12000]); stop()
})

let server, Component
before(async () => { server = await createTestServer(); Component = (await server.ssrLoadModule('/src/pages/AgentActivity.jsx')).default })
after(async () => server?.close())
for (const lang of ['ru', 'kk', 'en']) test(`real component provides localized keyboard controls in ${lang}`, async () => {
  const dict = JSON.parse(await readFile(new URL(`../src/i18n/locales/${lang}.json`, import.meta.url)))
  const i18n = createInstance(); await i18n.init({ lng: lang, resources: { [lang]: { translation: dict } } })
  const html = renderToStaticMarkup(createElement(I18nextProvider, { i18n }, createElement(MemoryRouter, {}, createElement(Component))))
  assert.ok(html.includes(dict.agentActivity.title)); assert.ok(html.includes(dict.agentActivity.description))
  assert.match(html, /maxLength="1000"/); assert.match(html, /for="agent-goal"/)
  assert.match(html, /aria-live="polite"/); assert.doesNotMatch(html, /agentActivity\.|Bearer|GROQ_API_KEY/)
  for (const group of ['run', 'model', 'tool']) for (const value of Object.values(dict.agentActivity.events[group])) assert.ok(value.length > 2)
})
