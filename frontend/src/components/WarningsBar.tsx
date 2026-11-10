import { useStore } from '../state/store'
import { ocrSkipGroupedMessages } from '../lib/ocrSkip'

export function WarningsBar() {
  const meta = useStore((s) => s.meta)
  const detection = useStore((s) => s.detection)
  const error = useStore((s) => s.error)
  const clearError = useStore((s) => s.clearError)
  const proposals = useStore((s) => s.proposals)
  const scrollToPage = useStore((s) => s.scrollToPage)

  const warnings: {
    level: 'error' | 'warn'
    text: string
    page?: number
    announcement?: boolean
  }[] = []

  // Manual boxes are skipped at export for non-PDF docs (no text offsets).
  // New draws are blocked at the source; this covers boxes that already exist
  // (restored sessions, API clients) so the skip is never a surprise.
  const staleBoxes = meta && meta.kind !== 'pdf'
    ? proposals.filter((p) => p.span == null && p.status !== 'rejected')
    : []
  if (staleBoxes.length > 0) {
    warnings.push({
      level: 'warn',
      text:
        `${staleBoxes.length} manual box(es) will NOT be applied to ` +
        `${meta!.kind.toUpperCase()} output — manual boxes have no text position in this ` +
        'format. Delete them and use “Redact every occurrence of…” in the sidebar.',
    })
  }

  if (error) warnings.push({ level: 'error', text: error })
  if (detection?.error) warnings.push({ level: 'error', text: `Detection failed: ${detection.error}` })
  const unOcrd = meta?.scanned_pages.filter((s) => !s.ocr_used) ?? []
  const ocrd = meta?.scanned_pages.filter((s) => s.ocr_used) ?? []
  const detectionDone = detection?.status === 'done'
  if (unOcrd.length > 0) {
    for (const text of ocrSkipGroupedMessages(unOcrd, detectionDone)) {
      const firstPage = unOcrd[0]?.page
      warnings.push({
        level: 'error',
        text,
        page: firstPage,
        announcement: true,
      })
    }
  }
  if (ocrd.length > 0) {
    const pages = ocrd.map((s) => s.page + 1).join(', ')
    warnings.push({
      level: 'warn',
      text:
        `Pages ${pages} were read with OCR — recognition can misread, so review ` +
        'proposals on those pages carefully (low-confidence ones especially).',
      page: ocrd[0]?.page,
      announcement: true,
    })
  }
  for (const w of detection?.warnings ?? []) warnings.push({ level: 'warn', text: w })

  if (warnings.length === 0) return null

  const pageCount = meta?.page_count ?? 0
  const canGoToPage = (page: number) => page >= 0 && page < pageCount

  return (
    <div className="warnings-bar" aria-live="polite">
      {warnings.map((w, i) => (
        <div
          key={i}
          className={`warning ${w.level}`}
          role={w.announcement || w.level === 'error' ? 'alert' : 'status'}
        >
          <span>{w.text}</span>
          <span className="warning-actions">
            {w.page != null && (
              <button
                type="button"
                className="mini"
                onClick={() => scrollToPage(w.page!)}
                disabled={!canGoToPage(w.page!)}
                title={
                  canGoToPage(w.page!)
                    ? `Jump to page ${w.page + 1}`
                    : `Page ${w.page + 1} is not available in this document`
                }
              >
                Go to p.{w.page + 1}
              </button>
            )}
            {i === 0 && error && (
              <button className="mini" onClick={clearError}>dismiss</button>
            )}
          </span>
        </div>
      ))}
    </div>
  )
}
