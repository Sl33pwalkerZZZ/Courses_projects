// Render the authored monospace grid without thousands of Canvas text calls.
// This renderer owns an AsciiLearning context with default 0px tracking.
// Browsers/font fallbacks that cannot preserve its advance use the original path.
const GLYPHS = ' .,:;=+*#%@'
export function createAsciiRenderer(context) {
  let cachedFont, cachedCell, spacing = null
  function render(frame, { cell, lineHeight, left, top }) {
    if (cachedFont !== context.font || cachedCell !== cell) {
      cachedFont = context.font
      cachedCell = cell
      spacing = null
      if ('letterSpacing' in context) {
        const advances = [...GLYPHS].map(glyph => context.measureText(glyph).width)
        const advance = advances[0]
        if (Number.isFinite(advance) && advance > 0 && advances.every(value => Math.abs(value - advance) < 0.001)) {
          spacing = `${cell - advance}px`
        }
      }
    }
    const previousSpacing = context.letterSpacing
    try {
      if (spacing !== null) context.letterSpacing = spacing
      frame.split('\n').forEach((line, row) => {
        if (spacing !== null) {
          if (line.trim()) context.fillText(line, left, top + row * lineHeight)
        } else {
          for (let column = 0; column < line.length; column += 1) {
            if (line[column] !== ' ') context.fillText(line[column], left + column * cell, top + row * lineHeight)
          }
        }
      })
    } finally {
      if (spacing !== null) context.letterSpacing = previousSpacing
    }
  }
  // Loading the real font can change metrics while leaving context.font unchanged.
  render.invalidate = () => { cachedFont = undefined }
  return render
}
