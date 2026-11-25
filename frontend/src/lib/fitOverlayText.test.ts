import { describe, expect, it } from 'vitest'
import { fitOverlayText } from './fitOverlayText'

describe('fitOverlayText', () => {
  it('keeps the PDF-matched size and box width when the string fits', () => {
    const fit = fitOverlayText('Hi', 80, 12, { fontSizePx: 11 })
    expect(fit.fontSize).toBe(11)
    expect(fit.width).toBe(80)
  })

  it('widens the cover instead of shrinking when the label is longer', () => {
    const fit = fitOverlayText('Organization 12', 28, 11, { fontSizePx: 11 })
    expect(fit.fontSize).toBe(11)
    expect(fit.width).toBeGreaterThan(28)
  })

  it('does not widen past maxWidthPx; shrinks type to keep the full string', () => {
    const fit = fitOverlayText('Organization 12 Extra Long Alias Text', 28, 11, {
      fontSizePx: 11,
      maxWidthPx: 40,
    })
    expect(fit.width).toBeLessThanOrEqual(40)
    expect(fit.fontSize).toBeLessThan(11)
    expect(fit.fontSize).toBeGreaterThanOrEqual(6)
  })
})
