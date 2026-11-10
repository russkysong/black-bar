import { useEffect, useMemo, useRef, useState } from 'react'
import { reviewCounts, useStore } from '../state/store'
import { scannedExportNextStep } from '../lib/ocrSkip'
import { exportReadinessLines } from '../lib/exportReadiness'
import { PreviewPdf } from './viewer/PreviewPdf'

const OFFICE_NAME: Record<string, string> = {
  docx: 'Word',
  pptx: 'PowerPoint',
  xlsx: 'Excel',
  html: 'HTML',
  md: 'Markdown',
}

const MODE_LABEL: Record<string, string> = {
  box: 'Black box',
  label: 'Alias labels',
  replace: 'Pseudonyms',
}

/**
 * Right-hand pane: server-rendered redacted preview (ground truth of what
 * PyMuPDF burns — not a client-side simulation) + the export flow with its
 * refusal handling.
 */
export function ExportPanel() {
  const previewUrl = useStore((s) => s.previewUrl)
  const previewStale = useStore((s) => s.previewStale)
  const meta = useStore((s) => s.meta)
  const proposals = useStore((s) => s.proposals)
  const exportInfo = useStore((s) => s.exportInfo)
  const exportRefusal = useStore((s) => s.exportRefusal)
  const busy = useStore((s) => s.busy)
  const pendingChanges = useStore((s) => s.pendingReviewChanges)
  const detecting = useStore((s) => s.detection?.status === 'running' || !!s.detectionStartedAt)
  const detection = useStore((s) => s.detection)
  const doExport = useStore((s) => s.doExport)
  const clearError = useStore((s) => s.clearError)
  const exportMode = useStore((s) => s.exportMode)
  const setExportMode = useStore((s) => s.setExportMode)

  const counts = reviewCounts(proposals)
  const [allowIncomplete, setAllowIncomplete] = useState(false)
  const [pagesReviewed, setPagesReviewed] = useState(false)
  const [residualRisk, setResidualRisk] = useState(false)
  const [techOpen, setTechOpen] = useState(false)
  const [previewExpanded, setPreviewExpanded] = useState(false)
  const [previewZoom, setPreviewZoom] = useState(1)
  const refusalRef = useRef<HTMLDivElement>(null)
  const paneRef = useRef<HTMLElement>(null)

  const scannedPages = meta?.scanned_pages ?? []
  const unscanned = scannedPages.filter((s) => !s.ocr_used)
  const ocrPages = scannedPages.filter((s) => s.ocr_used)
  const hasUnresolvedScan = unscanned.length > 0

  const incompleteBlocked = counts.pending > 0 && !allowIncomplete
  // Scan risk acknowledgement is required separately; do not fold into canExport.
  const canExport =
    counts.accepted > 0 && !busy && !pendingChanges && !detecting && !incompleteBlocked

  const readinessLines = exportReadinessLines({
    detectionStatus: detection?.status,
    proposalCount: proposals.length,
    accepted: counts.accepted,
    pending: counts.pending,
    failedOcrPages: unscanned.length,
    verificationFailed: exportRefusal?.code === 'verification_failed',
    verified: Boolean(exportInfo),
  })

  const MODES = [
    {
      value: 'box' as const,
      label: 'Black box',
      title: 'Classic visual redaction: content removed, black boxes burned in',
    },
    {
      value: 'label' as const,
      label: 'Alias labels',
      title:
        'Black boxes carry stable labels like "Person 1"; the PDF carries labels; the sensitive manifest contains originals and must stay private',
    },
    {
      value: 'replace' as const,
      label: 'Pseudonyms',
      title:
        'Originals are physically replaced with stable realistic fakes as real extractable text (subtle marker shows substitution). The same original gets the same fake in every document on this machine. A sensitive legend.json maps fakes back to originals.',
    },
  ]

  const refusalUserMessage = useMemo(() => {
    if (!exportRefusal) return null
    switch (exportRefusal.code) {
      case 'verification_failed':
        return 'Export blocked: some accepted text may still be extractable from the file.'
      case 'scanned_pages':
        return 'Export blocked: some pages look scanned and were not OCR’d, so text there may not be redacted.'
      case 'review_incomplete':
        return 'Export blocked: some proposals are still unreviewed.'
      case 'replacement_collision':
        return 'Export blocked: a replacement would re-introduce accepted original text.'
      case 'no_redactions':
        return 'Export blocked: accept at least one redaction first.'
      default:
        return exportRefusal.message || exportRefusal.detail
    }
  }, [exportRefusal])

  const refusalNextSteps = useMemo(() => {
    if (!exportRefusal) return null
    switch (exportRefusal.code) {
      case 'verification_failed':
        return 'Adjust or re-draw boxes on the listed text, re-run Preview, then export again.'
      case 'scanned_pages':
        return scannedExportNextStep(unscanned.map((s) => s.ocr_skip_reason))
      case 'review_incomplete':
        return 'Accept or reject remaining proposals, or allow incomplete review below.'
      case 'replacement_collision':
        return 'Change the conflicting replacement text, then export again.'
      default:
        return null
    }
  }, [exportRefusal, unscanned])

  useEffect(() => {
    if (exportRefusal) refusalRef.current?.focus()
  }, [exportRefusal])

  useEffect(() => {
    if (!previewUrl) return
    paneRef.current?.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
  }, [previewUrl])

  const unscannedKey = unscanned.map((s) => s.page).join(',')
  useEffect(() => {
    setPagesReviewed(false)
    setResidualRisk(false)
  }, [meta?.id, unscannedKey])

  useEffect(() => {
    if (!previewExpanded) return
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setPreviewExpanded(false)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [previewExpanded])

  const pageList = unscanned.map((s) => s.page + 1).join(', ')
  const scanAckReady = pagesReviewed && residualRisk
  const exportWithScanRisk = () => doExport(true, !allowIncomplete)

  const previewToolbar = previewUrl ? (
    <div className="preview-toolbar">
      <button
        type="button"
        className="mini"
        onClick={() => setPreviewZoom((z) => Math.max(0.6, +(z - 0.15).toFixed(2)))}
        title="Zoom out"
      >
        −
      </button>
      <span className="zoom-label">{Math.round(previewZoom * 100)}%</span>
      <button
        type="button"
        className="mini"
        onClick={() => setPreviewZoom((z) => Math.min(2.5, +(z + 0.15).toFixed(2)))}
        title="Zoom in"
      >
        +
      </button>
      <button type="button" className="mini" onClick={() => setPreviewZoom(1)} title="Reset zoom">
        Fit
      </button>
      <button
        type="button"
        className="mini"
        onClick={() => setPreviewExpanded((v) => !v)}
        aria-pressed={previewExpanded}
        title={previewExpanded ? 'Exit expanded preview' : 'Expand authoritative preview'}
      >
        {previewExpanded ? 'Exit expand' : 'Expand'}
      </button>
    </div>
  ) : null

  const officeHint = meta && meta.kind !== 'pdf' ? (
    <p className="hint export-hint">
      {OFFICE_NAME[meta.kind]} document: the review PDF and shareable proof
      are not a page-faithful copy of the original layout. Highlight
      positions are approximate; edits in the .{meta.kind} file are exact.
      Prefer the PDF for sharing. Text inside embedded images is OCR&apos;d
      and box-redacted (pixels destroyed), whatever the chosen style.
    </p>
  ) : null

  const previewBody = previewUrl ? (
    <PreviewPdf url={previewUrl} zoom={previewZoom} />
  ) : (
    <div className="preview-placeholder">
      <p>Accept proposals, then click <strong>Preview</strong> to see the actual
      redacted output rendered by the server.</p>
    </div>
  )

  return (
    <section className={`export-pane${previewExpanded ? ' preview-expanded' : ''}`} ref={paneRef}>
      <div className="export-header">
        <h2>Redacted preview</h2>
        {previewUrl && previewStale && <span className="badge warn">stale — re-run Preview</span>}
        {previewToolbar}
      </div>
      {officeHint}
      {!previewExpanded && previewBody}

      {previewExpanded && (
        <div className="preview-expand-backdrop" role="dialog" aria-modal="true" aria-label="Expanded redacted preview">
          <div className="preview-expand-shell">
            <div className="export-header">
              <h2>Redacted preview</h2>
              {previewUrl && previewStale && <span className="badge warn">stale — re-run Preview</span>}
              {previewToolbar}
            </div>
            {previewBody}
          </div>
        </div>
      )}

      <div className="export-footer">
        <div className="mode-select" role="radiogroup" aria-label="Redaction style">
          {MODES.map((m) => (
            <label key={m.value} className="alias-toggle" title={m.title}>
              <input
                type="radio"
                name="export-mode"
                checked={exportMode === m.value}
                onChange={() => setExportMode(m.value)}
              />
              {m.label}
            </label>
          ))}
        </div>
        {exportMode === 'replace' && (
          <p className="hint export-hint">
            Same original → same fake, in every document on this machine. The
            legend file maps fakes back to originals — <strong>never share it
            with the redacted file</strong>.
          </p>
        )}

        <div className="export-readiness" aria-label="Export readiness">
          <div className="readiness-row">
            <span>{counts.pending} pending</span>
            <span className="ok">{counts.accepted} accepted</span>
            <span className="muted">{counts.rejected} rejected</span>
          </div>
          <div className="readiness-row muted">
            Style: {MODE_LABEL[exportMode] ?? exportMode}
            {ocrPages.length > 0 && <> · OCR on {ocrPages.length} page{ocrPages.length === 1 ? '' : 's'}</>}
            {unscanned.length > 0 && (
              <> · {unscanned.length} unscanned image page{unscanned.length === 1 ? '' : 's'}</>
            )}
          </div>
          <p className="readiness-promise">
            Export checks accepted redactions. Review the whole document for sensitive content that detection may have missed.
          </p>
          {readinessLines.length > 0 && (
            <ul className="readiness-states">
              {readinessLines.map((line) => (
                <li key={line}>{line}</li>
              ))}
            </ul>
          )}
          {counts.pending > 0 && (
            <label className="alias-toggle readiness-override">
              <input
                type="checkbox"
                checked={allowIncomplete}
                onChange={(e) => setAllowIncomplete(e.target.checked)}
              />
              Export with {counts.pending} unreviewed proposal{counts.pending === 1 ? '' : 's'}
            </label>
          )}
        </div>

        {hasUnresolvedScan && !exportInfo && (
          <div className="scan-risk-panel" role="region" aria-label="Unresolved scanned pages">
            <p className="scan-risk-title">
              Unresolved image-only page{unscanned.length === 1 ? '' : 's'} (1-based):{' '}
              <strong>{pageList}</strong>
            </p>
            <p className="export-hint">
              Text on these pages was not OCR’d successfully. Draw manual boxes, fix OCR
              (run <code>redactor doctor</code>, set <code>REDACTOR_OCR_LANG</code>, restart),
              or acknowledge residual risk below before export can proceed with scan risk.
            </p>
            <label className="alias-toggle">
              <input
                type="checkbox"
                checked={pagesReviewed}
                onChange={(e) => setPagesReviewed(e.target.checked)}
              />
              I reviewed every listed page for sensitive text
            </label>
            <label className="alias-toggle">
              <input
                type="checkbox"
                checked={residualRisk}
                onChange={(e) => setResidualRisk(e.target.checked)}
                disabled={!pagesReviewed}
              />
              I accept residual OCR risk on those pages
            </label>
          </div>
        )}

        {busy && <div className="busy" aria-live="polite">{busy}</div>}

        {exportRefusal && (
          <div
            ref={refusalRef}
            className={`refusal ${exportRefusal.code}`}
            role="alert"
            tabIndex={-1}
          >
            <p className="refusal-user">{refusalUserMessage}</p>
            {refusalNextSteps && <p className="refusal-next">{refusalNextSteps}</p>}
            {exportRefusal.leaks.length > 0 && (
              <details open={techOpen} onToggle={(e) => setTechOpen((e.target as HTMLDetailsElement).open)}>
                <summary>Technical findings</summary>
                <ul>
                  {exportRefusal.leaks.slice(0, 12).map((l, i) => <li key={i}>{l}</li>)}
                </ul>
              </details>
            )}
            {exportRefusal.code === 'scanned_pages' && (
              <div className="scanned-override">
                {unscanned.length > 0 && (
                  <p className="export-hint">
                    Image-only pages (1-based): {pageList}
                  </p>
                )}
                <label className="alias-toggle">
                  <input
                    type="checkbox"
                    checked={pagesReviewed}
                    onChange={(e) => setPagesReviewed(e.target.checked)}
                  />
                  I reviewed every listed page for sensitive text
                </label>
                <label className="alias-toggle">
                  <input
                    type="checkbox"
                    checked={residualRisk}
                    onChange={(e) => setResidualRisk(e.target.checked)}
                    disabled={!pagesReviewed}
                  />
                  I accept residual OCR risk on those pages
                </label>
                <button
                  className="danger"
                  disabled={!scanAckReady}
                  onClick={exportWithScanRisk}
                >
                  Export with scanned-page risk
                </button>
              </div>
            )}
            <button className="mini" onClick={clearError}>dismiss</button>
          </div>
        )}

        {exportInfo ? (
          <div className="export-done">
            <span className="badge ok">Accepted redactions verified ✓</span>
            <div className="export-safe-downloads">
              <a className="button primary" href={exportInfo.redacted_url} download>
                {exportInfo.censored_url ? 'Redacted PDF proof' : 'Download redacted PDF'}
              </a>
              {exportInfo.censored_url && (
                <a
                  className="button"
                  href={exportInfo.censored_url}
                  download
                  title="Editable censored office file (hardened: metadata, comments, and hidden data stripped). The PDF proof is the recommended artifact for sharing."
                >
                  Censored .{meta?.kind ?? 'docx'} (your records)
                </a>
              )}
              {exportInfo.receipt_url && (
                <a className="button" href={exportInfo.receipt_url} download>
                  Verification receipt (no original text)
                </a>
              )}
            </div>

            <div className="export-share-checklist" aria-label="What to send to cloud AI">
              <h3>What to send to cloud AI</h3>
              <ol>
                <li>Prefer the redacted <strong>PDF proof</strong> for ChatGPT, Claude, and similar tools.</li>
                <li>Keep the <strong>manifest and legend private</strong> — both contain original sensitive text.</li>
                {exportInfo.censored_url && (
                  <li>Prefer the PDF over the censored Office file for external AI.</li>
                )}
              </ol>
            </div>

            <SensitiveDownloads manifestUrl={exportInfo.manifest_url} legendUrl={exportInfo.legend_url} />
          </div>
        ) : hasUnresolvedScan ? (
          <button
            className="primary export-button"
            disabled={!canExport || !scanAckReady}
            onClick={exportWithScanRisk}
            title={
              !scanAckReady
                ? 'Review every listed image-only page and accept residual OCR risk above'
                : incompleteBlocked
                  ? 'Review remaining proposals, or allow incomplete review above'
                  : counts.accepted === 0
                    ? 'Accept at least one redaction'
                    : 'Export with acknowledged scanned-page risk'
            }
          >
            Export with scan risk ({counts.accepted} redaction{counts.accepted === 1 ? '' : 's'})
          </button>
        ) : (
          <button
            className="primary export-button"
            disabled={!canExport}
            onClick={() => doExport(false, !allowIncomplete)}
            title={
              incompleteBlocked
                ? 'Review remaining proposals, or allow incomplete review above'
                : counts.accepted === 0
                  ? 'Accept at least one redaction'
                  : 'Export and verify extraction safety'
            }
          >
            Export ({counts.accepted} redaction{counts.accepted === 1 ? '' : 's'})
          </button>
        )}
        {exportInfo && (
          <button
            className="mini"
            onClick={() => {
              useStore.setState({ exportInfo: null })
            }}
          >
            export again
          </button>
        )}
      </div>
    </section>
  )
}


function SensitiveDownloads({ manifestUrl, legendUrl }: { manifestUrl: string; legendUrl: string | null }) {
  const [open, setOpen] = useState(false)
  const [confirmed, setConfirmed] = useState(false)
  return (
    <div className="legend-zone">
      <button type="button" className="mini danger-ghost" aria-expanded={open}
        onClick={() => { setOpen(!open); setConfirmed(false) }}>
        {open ? 'Hide' : 'Show'} sensitive audit files
      </button>
      {open && (
        <div className="legend-confirm">
          <p>
            The manifest contains original detected text and review decisions.
            The legend, when present, maps replacements back to originals.
            Both are as sensitive as the source document. Keep them in your private matter records.
          </p>
          <label className="alias-toggle">
            <input type="checkbox" checked={confirmed} onChange={(e) => setConfirmed(e.target.checked)} />
            I will keep the manifest and legend private
          </label>
          {confirmed && (
            <>
              <a className="button danger" href={manifestUrl} download>Download manifest (sensitive)</a>
              {legendUrl && <a className="button danger" href={legendUrl} download>Download legend (sensitive)</a>}
            </>
          )}
        </div>
      )}
    </div>
  )
}
