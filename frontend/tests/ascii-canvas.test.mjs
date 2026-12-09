import assert from 'node:assert/strict'
import { test } from 'node:test'
import { createAsciiRenderer } from '../src/utils/asciiCanvas.js'
import { createAsciiFrame } from '../src/utils/asciiLearning.js'

function fixture({ supported = true, proportional = false } = {}) {
  const calls = [], measures = []
  const context = { font: '10px mono', measureText(glyph) { measures.push(glyph); return { width: proportional && glyph === '@' ? 7 : 6 } }, fillText(...args) { calls.push([...args, this.letterSpacing]) } }
  if (supported) context.letterSpacing = '0px'
  return { context, calls, measures }
}
const geometry = { cell: 6.2, lineHeight: 12.4, left: 4, top: 9 }

test('monospaced rendering batches visible rows, preserves authored advance and restores state', () => {
  const { context, calls } = fixture()
  createAsciiRenderer(context)('  @#\n    \n .', geometry)
  assert.equal(calls.length, 2)
  assert.deepEqual(calls.map(c => c.slice(0, 3)), [['  @#', 4, 9], [' .', 4, 33.8]])
  assert.ok(calls.every(c => Math.abs(parseFloat(c[3]) - 0.2) < 1e-9))
  assert.equal(context.letterSpacing, '0px')
})
for (const options of [{ supported: false }, { proportional: true }]) {
  test(`fallback retains each glyph's original position ${JSON.stringify(options)}`, () => {
    const { context, calls } = fixture(options)
    createAsciiRenderer(context)(' @\n# ', geometry)
    assert.deepEqual(calls.map(c => c.slice(0, 3)), [['@', 10.2, 9], ['#', 4, 21.4]])
    if (options.supported === false) assert.equal('letterSpacing' in context, false)
  })
}
test('font/size changes and explicit font-ready invalidation refresh cached metrics', () => {
  const { context, measures } = fixture(), render = createAsciiRenderer(context)
  render('@', geometry); const count = measures.length
  render('@', geometry); assert.equal(measures.length, count)
  context.font = '11px mono'; render('@', geometry); assert.equal(measures.length, count * 2)
  render('@', { ...geometry, cell: 7 }); assert.equal(measures.length, count * 3)
  render.invalidate(); render('@', { ...geometry, cell: 7 }); assert.equal(measures.length, count * 4)
})
test('real generated frames use at most one draw call per nonempty row', () => {
  const { context, calls } = fixture(), frame = createAsciiFrame(3)
  createAsciiRenderer(context)(frame, geometry)
  assert.equal(calls.length, frame.split('\n').filter(line => line.trim()).length)
  assert.ok(calls.length < frame.replace(/\s/g, '').length / 10)
})
test('canvas state is restored if text rendering throws', () => {
  const { context } = fixture(); context.fillText = () => { throw Error('draw failed') }
  assert.throws(() => createAsciiRenderer(context)('@', geometry), /draw failed/)
  assert.equal(context.letterSpacing, '0px')
})
