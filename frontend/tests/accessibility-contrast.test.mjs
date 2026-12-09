import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { test } from 'node:test'

function luminance(rgb) {
  return rgb.map(value => {
    const s = value / 255
    return s <= 0.04045 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4
  }).reduce((sum, value, i) => sum + value * [0.2126, 0.7152, 0.0722][i], 0)
}

// These backgrounds are measured pixels beneath the hero stage label in the
// actual light-theme liquid backdrop, not the nominal opaque surface token.
for (const background of [[187, 208, 222], [188, 209, 222], [191, 211, 224]]) {
  test(`light secondary text keeps AA contrast over sampled liquid background ${background}`, async () => {
    const css = await readFile(new URL('../src/styles/v2-tokens.css', import.meta.url), 'utf8')
    const light = css.slice(css.indexOf(':root[data-theme="light"]'))
    const hex = light.match(/--v2-text-muted:\s*#([\da-f]{6})/i)?.[1]
    assert.ok(hex, 'Use the actual light semantic token')
    const text = hex.match(/../g).map(value => parseInt(value, 16))
    const ratio = (luminance(background) + 0.05) / (luminance(text) + 0.05)
    assert.ok(ratio >= 4.5, `Measured backdrop contrast ${ratio.toFixed(3)} must be at least 4.5`)
    // Keep evidence useful: the former token failed on the darkest sample.
    if (background[0] === 187) assert.ok((luminance(background) + 0.05) / (luminance([67, 91, 109]) + 0.05) < 4.5)
  })
}
