/** Fallback when PDF.js style for the span is unknown. */
export const OVERLAY_BODY_FONT =
  '"Times New Roman", Times, Batang, "Nanum Myeongjo", "Noto Serif KR", serif'

const MIN_FONT_PX = 6

let measureCtx: CanvasRenderingContext2D | null = null

function ctx(): CanvasRenderingContext2D | null {
  if (measureCtx) return measureCtx
  if (typeof document === 'undefined') return null
  const canvas = document.createElement('canvas')
  measureCtx = canvas.getContext('2d')
  return measureCtx
}

function measureWidth(text: string, fontSize: number, fontFamily: string): number {
  const c = ctx()
  if (!c) return text.length * fontSize * 0.55
  c.font = `400 ${fontSize}px ${fontFamily}`
  return c.measureText(text).width
}

/**
 * Lay out substitute text for a redaction span.
 * Prefer the PDF-matched font size; never ellipsize. Widen within `maxWidthPx`
 * when the substitute is longer; if still too long, shrink down to a floor.
 */
export function fitOverlayText(
  text: string,
  boxWidthPx: number,
  boxHeightPx: number,
  opts?: { fontSizePx?: number; fontFamily?: string; maxWidthPx?: number },
): { fontSize: number; width: number; fontFamily: string } {
  const fontFamily = opts?.fontFamily || OVERLAY_BODY_FONT
  const pad = 2
  const preferred =
    opts?.fontSizePx && opts.fontSizePx > 0
      ? opts.fontSizePx
      : Math.max(7, Math.min(16, boxHeightPx * 0.78))
  const cap =
    opts?.maxWidthPx != null && opts.maxWidthPx > 0 ? opts.maxWidthPx : null

  const atPreferred = measureWidth(text, preferred, fontFamily) + pad
  if (atPreferred <= boxWidthPx) {
    return { fontSize: preferred, width: boxWidthPx, fontFamily }
  }
  if (cap == null || atPreferred <= cap) {
    return { fontSize: preferred, width: Math.max(boxWidthPx, atPreferred), fontFamily }
  }

  // Hit the page edge: keep the full string by shrinking type, not spilling.
  const fitWidth = Math.max(boxWidthPx, cap)
  let lo = MIN_FONT_PX
  let hi = preferred
  let best = MIN_FONT_PX
  while (lo <= hi) {
    const mid = (lo + hi) / 2
    if (measureWidth(text, mid, fontFamily) + pad <= fitWidth) {
      best = mid
      lo = mid + 0.25
    } else {
      hi = mid - 0.25
    }
  }
  return { fontSize: best, width: fitWidth, fontFamily }
}
