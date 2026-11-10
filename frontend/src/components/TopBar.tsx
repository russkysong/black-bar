import { useMemo, useState } from 'react'
import { localOcrReady } from '../lib/ocrSkip'
import { reviewCounts, useStore } from '../state/store'

type EnvTone = 'ok' | 'warn'

export function environmentSummary(
  tools: Record<string, boolean>,
): { label: string; tone: EnvTone; detail: string[] } {
  const ocrReady = localOcrReady(tools)
  const loReady = Boolean(tools.libreoffice)
  const parts: string[] = []
  parts.push(ocrReady ? 'OCR ready' : 'OCR missing')
  parts.push(loReady ? 'legacy conversion ready' : 'legacy conversion unavailable')

  const detail: string[] = []
  if (loReady) {
    detail.push('LibreOffice ready for .doc / .hwp / .hwpx')
  } else {
    detail.push(
      'LibreOffice missing — save legacy Word/HWP as .docx or PDF before upload. ' +
        'Run `redactor doctor` to verify, then restart the app.',
    )
  }
  if (ocrReady) {
    detail.push('Local OCR engine ready for scanned pages')
  } else {
    detail.push(
      'OCR missing — scanned pages need it. Install tesseract (default) or ' +
        'paddleocr, run `redactor doctor`, then restart the app.',
    )
  }
  if (!ocrReady) {
    detail.push(
      'OCR language: set REDACTOR_OCR_LANG (e.g. eng, kor, or auto), then restart. ' +
        'Confirm with `redactor doctor`.',
    )
  } else {
    detail.push(
      'OCR language: set REDACTOR_OCR_LANG=eng|kor|auto and restart the app if scans misread. ' +
        'Confirm with `redactor doctor`.',
    )
  }
  if (tools.paddleocr) {
    detail.push(
      'PaddleOCR is installed but inactive until REDACTOR_OCR_BACKEND=paddle and ' +
        'an explicit REDACTOR_OCR_LANG (eng or kor) are set, then restart the app. ' +
        'Auto language still needs tesseract.',
    )
  } else if (!ocrReady) {
    detail.push(
      "Optional PaddleOCR: pip install -e '.[ocr-paddle]', set REDACTOR_OCR_BACKEND=paddle " +
        "and REDACTOR_OCR_LANG=eng|kor, then restart.",
    )
  }
  if (tools.presidio || tools.gliner) {
    detail.push('Extra local detectors installed (used only on Thorough / Find more)')
  } else {
    detail.push('Extra local detectors not installed (optional for Thorough)')
  }

  const impaired = !ocrReady || !loReady
  return {
    label: parts.join(' · '),
    tone: impaired ? 'warn' : 'ok',
    detail,
  }
}

export function TopBar() {
  const meta = useStore((s) => s.meta)
  const detection = useStore((s) => s.detection)
  const proposals = useStore((s) => s.proposals)
  const config = useStore((s) => s.config)
  const busy = useStore((s) => s.busy)
  const previewStale = useStore((s) => s.previewStale)
  const previewUrl = useStore((s) => s.previewUrl)
  const startDetection = useStore((s) => s.startDetection)
  const makePreview = useStore((s) => s.makePreview)
  const newDocument = useStore((s) => s.newDocument)
  const [envOpen, setEnvOpen] = useState(false)

  const tools = (config?.tools ?? {}) as Record<string, boolean>
  const env = useMemo(
    () => environmentSummary(tools),
    // tools fields are stable enough for the chip label
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [config?.tools],
  )

  if (!meta) return null

  const running = detection?.status === 'running'
  const counts = reviewCounts(proposals)
  const hasResults = proposals.length > 0 || detection?.status === 'done'
  const detectLabel = running
    ? 'Detecting…'
    : hasResults
      ? 'Re-detect'
      : 'Detect'
  const hasExtras = Boolean(tools.presidio || tools.gliner)
  const previewPrimary =
    hasResults && counts.accepted > 0 && (previewStale || !previewUrl)

  return (
    <header className="topbar">
      <div className="brand" title="Black-Bar">
        <img className="brand-mark" src="/favicon.svg" alt="" width={17} height={17} />
        Black-Bar
      </div>
      <div className="doc-name" title={meta.filename}>
        {meta.filename} <span className="muted">· {meta.page_count} page{meta.page_count === 1 ? '' : 's'}</span>
      </div>

      <div className="topbar-actions">
        <span
          className="badge ok"
          title="Privacy: the review UI talks only to the localhost Black-Bar API. Capability status is separate."
        >
          Local only
        </span>

        {config && (
          <div className="env-chip-wrap">
            <button
              type="button"
              className={`badge env-chip ${env.tone}`}
              aria-expanded={envOpen}
              aria-controls="env-detail"
              title="Local capability status (OCR, conversion). Privacy is the Local only badge."
              onClick={() => setEnvOpen((v) => !v)}
            >
              {env.label}
            </button>
            {envOpen && (
              <div id="env-detail" className="env-detail" role="region" aria-label="Capability details">
                <ul>
                  {env.detail.map((line) => (
                    <li key={line}>{line}</li>
                  ))}
                </ul>
                <p className="env-doctor-hint muted">
                  Exact check: run <code>redactor doctor</code> in the project venv, fix missing tools,
                  then restart the Black-Bar app so config reloads.
                </p>
              </div>
            )}
          </div>
        )}

        <button
          type="button"
          className={hasResults ? undefined : 'primary'}
          onClick={() => startDetection('standard')}
          disabled={running || !!busy}
          title="Standard detection: regex, contract structure, and local NER. High precision. Nothing leaves this machine."
        >
          {detectLabel}
        </button>

        <button
          type="button"
          className="mini"
          onClick={() => startDetection('thorough')}
          disabled={running || !!busy}
          title={
            hasExtras
              ? 'Thorough: look harder with extra local detectors (e.g. GLiNER). May flag more noise — review carefully.'
              : 'Thorough: look harder. Extra local detectors (GLiNER/Presidio) are optional — install for more coverage.'
          }
        >
          Find more
        </button>

        <button
          type="button"
          className={previewPrimary ? 'primary' : undefined}
          onClick={makePreview}
          disabled={running || !!busy || counts.accepted === 0}
          title={
            counts.accepted === 0
              ? 'Accept at least one redaction before Preview'
              : previewStale
                ? 'Decisions changed since last preview — re-run Preview'
                : 'Authoritative server-burned redacted preview'
          }
        >
          Preview{previewStale && counts.accepted > 0 ? ' *' : ''}
        </button>

        <button
          type="button"
          className="mini"
          onClick={newDocument}
          disabled={running || !!busy}
          title="Leave this document and upload another"
        >
          New
        </button>
      </div>
    </header>
  )
}
