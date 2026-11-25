import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { reviewCounts, useStore } from '../state/store'
import { scannedExportNextStep } from '../lib/ocrSkip'
import { exportReadinessLines } from '../lib/exportReadiness'
import { IconAlert, IconCheck, IconDownload, IconLock } from './icons'

const MODE_LABEL: Record<string, string> = {
  box: 'Black out',
  label: 'Label',
  replace: 'Replace',
}

/**
 * Right-hand pane: export readiness, refusal handling, and downloads.
 * Redaction style is chosen on the main document viewer (live overlay).
 */
export function ExportPanel() {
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

  const counts = reviewCounts(proposals)
  const [allowIncomplete, setAllowIncomplete] = useState(false)
  const [pagesReviewed, setPagesReviewed] = useState(false)
  const [residualRisk, setResidualRisk] = useState(false)
  const [techOpen, setTechOpen] = useState(false)
  const refusalRef = useRef<HTMLDivElement>(null)

  const scannedPages = meta?.scanned_pages ?? []
  const unscanned = scannedPages.filter((s) => !s.ocr_used)
  const ocrPages = scannedPages.filter((s) => s.ocr_used)
  const hasUnresolvedScan = unscanned.length > 0

  const incompleteBlocked = counts.pending > 0 && !allowIncomplete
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

  const refusalUserMessage = useMemo(() => {
    if (!exportRefusal) return null
    switch (exportRefusal.code) {
      case 'verification_failed':
        return 'Export blocked: some accepted text may still be extractable from the file.'
      case 'scanned_pages':
        return 'Export blocked: some pages look scanned and were not OCR’d, so text there may not be redacted.'
      case 'review_incomplete':
        return 'Export blocked: some changes are still open.'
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
        return 'Adjust or re-draw boxes on the listed text, then export again.'
      case 'scanned_pages':
        return scannedExportNextStep(unscanned.map((s) => s.ocr_skip_reason))
      case 'review_incomplete':
        return 'Accept or reject the open changes, or allow export with open changes below.'
      case 'replacement_collision':
        return 'Change the conflicting replacement text, then export again.'
      default:
        return null
    }
  }, [exportRefusal, unscanned])

  useEffect(() => {
    if (exportRefusal) refusalRef.current?.focus()
  }, [exportRefusal])

  const unscannedKey = unscanned.map((s) => s.page).join(',')
  useEffect(() => {
    setPagesReviewed(false)
    setResidualRisk(false)
  }, [meta?.id, unscannedKey])

  const pageList = unscanned.map((s) => s.page + 1).join(', ')
  const scanAckReady = pagesReviewed && residualRisk
  const exportWithScanRisk = () => doExport(true, !allowIncomplete)

  const officeHint = meta && meta.kind !== 'pdf' ? (
    <p className="hint export-hint">
      Office document: highlight positions on the review PDF are approximate;
      edits in the .{meta.kind} file are exact. Prefer the PDF proof for sharing.
    </p>
  ) : null

  return (
    <section className="export-pane export-pane-compact">
      <div className="export-header">
        <h2>Export</h2>
        <span className="export-sub">Verified on export</span>
      </div>
      {officeHint}

      <div className="export-footer">
        {exportMode === 'replace' && (
          <p className="hint export-hint">
            Replace: the same original always gets the same stand-in on this machine. The legend
            maps stand-ins back to originals — <strong>never share it with the
            redacted file</strong>. Style is set on the document viewer.
          </p>
        )}

        <div className="export-readiness" aria-label="Export readiness">
          <ul className="checklist">
            <CheckItem done={detection?.status === 'done'}>
              {detection?.status === 'done'
                ? `Detection complete · ${proposals.length} finding${proposals.length === 1 ? '' : 's'}`
                : detecting ? 'Detection running…' : 'Detection not run yet'}
            </CheckItem>
            <CheckItem done={counts.accepted > 0}>
              {counts.accepted} redaction{counts.accepted === 1 ? '' : 's'} accepted
            </CheckItem>
            <CheckItem done={counts.pending === 0} warn={counts.pending > 0}>
              {counts.pending === 0
                ? `All findings decided · ${counts.rejected} rejected`
                : `${counts.pending} open change${counts.pending === 1 ? '' : 's'} to review`}
            </CheckItem>
            <CheckItem done={unscanned.length === 0} warn={unscanned.length > 0}>
              {unscanned.length > 0
                ? `${unscanned.length} unscanned image page${unscanned.length === 1 ? '' : 's'}`
                : ocrPages.length > 0
                  ? `OCR read ${ocrPages.length} page${ocrPages.length === 1 ? '' : 's'}`
                  : 'No image-only pages'}
            </CheckItem>
          </ul>
          <div className="readiness-row">
            Style: <strong>{MODE_LABEL[exportMode] ?? exportMode}</strong>
          </div>
          <p className="readiness-promise">
            Export checks accepted redactions.
          </p>
          {readinessLines.some((line) => !line.includes('still unreviewed')) && (
            <ul className="readiness-states">
              {readinessLines.filter((line) => !line.includes('still unreviewed')).map((line) => (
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
              Export with {counts.pending} open change{counts.pending === 1 ? '' : 's'}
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
            <span className="verified-banner"><IconCheck size={14} />Accepted redactions verified</span>
            <div className="export-safe-downloads">
              <a className="button primary" href={exportInfo.redacted_url} download>
                <IconDownload size={14} />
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
                  <IconDownload size={14} />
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
        <IconLock size={13} />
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


function CheckItem({ done, warn, children }: { done: boolean; warn?: boolean; children: ReactNode }) {
  const state = done ? 'done' : warn ? 'warn' : 'todo'
  return (
    <li className={`check check-${state}`}>
      <span className="check-mark" aria-hidden="true">
        {state === 'done' ? <IconCheck size={11} /> : state === 'warn' ? <IconAlert size={11} /> : null}
      </span>
      <span>{children}</span>
    </li>
  )
}
