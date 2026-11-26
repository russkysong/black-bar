import { useMemo, useState } from 'react'
import { localOcrReady } from '../lib/ocrSkip'
import { reviewCounts, useStore } from '../state/store'
import {
  IconAlert, IconCheck, IconDot, IconFile, IconLock, IconPlus, IconFindMore,
} from './icons'

type EnvTone = 'ok' | 'warn'

export function environmentSummary(
  tools: Record<string, boolean>,
): { label: string; tone: EnvTone; detail: string[] } {
  const ocrReady = localOcrReady(tools)
  const loReady = Boolean(tools.libreoffice)
  const loGuarded = !loReady && Boolean(tools.libreoffice_crash_guard)
  const parts: string[] = []
  parts.push(ocrReady ? 'OCR ready' : 'OCR missing')
  parts.push(
    loReady
      ? 'legacy conversion ready'
      : loGuarded
        ? 'legacy conversion off'
        : 'legacy conversion unavailable',
  )

  // hwpforge opens .hwp natively; then only .doc depends on LibreOffice.
  const legacy = tools.hwp ? 'older Word files (.doc)' : 'older Word/Hangul files (.doc / .hwp)'
  const legacyExts = tools.hwp ? '.doc' : '.doc / .hwp'
  const detail: string[] = []
  if (tools.hwp) detail.push('Hangul .hwp files open without LibreOffice')
  if (loReady) {
    detail.push(`LibreOffice ready for ${legacyExts}`)
  } else if (loGuarded) {
    detail.push(
      'LibreOffice is installed but turned off, so macOS does not show "soffice quit unexpectedly" dialogs. ' +
        `Save ${legacy} as .docx, .hwpx or PDF before upload. ` +
        'To turn it on anyway, set REDACTOR_PROOF_APP_CONVERTERS=true and restart the app.',
    )
  } else {
    detail.push(
      `LibreOffice missing — save ${legacy} as .docx, .hwpx or PDF before upload. ` +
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
  const exportInfo = useStore((s) => s.exportInfo)
  const startDetection = useStore((s) => s.startDetection)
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
  const hasResults = proposals.length > 0 || detection?.status === 'done'
  const detectLabel = running
    ? 'Detecting…'
    : hasResults
      ? 'Re-detect'
      : 'Detect'
  const hasExtras = Boolean(tools.presidio || tools.gliner)

  const counts = reviewCounts(proposals)
  const decided = counts.accepted + counts.rejected
  const detectState: StepState = running ? 'active' : hasResults ? 'done' : 'todo'
  const reviewState: StepState =
    !hasResults ? 'todo' : proposals.length > 0 && counts.pending === 0 ? 'done' : 'active'
  const exportState: StepState = exportInfo ? 'done' : reviewState === 'done' ? 'active' : 'todo'
  const loGuarded = !tools.libreoffice && Boolean(tools.libreoffice_crash_guard)
  const missing = [!localOcrReady(tools) && 'OCR', !tools.libreoffice && !loGuarded && 'LibreOffice'].filter(Boolean)
  const envShort =
    env.tone === 'ok'
      ? 'Tools ready'
      : [missing.length > 0 && `${missing.join(' + ')} missing`, loGuarded && 'LibreOffice off']
          .filter(Boolean)
          .join(' · ')

  return (
    <header className="topbar">
      <div className="brand" title="Black-Bar">
        <img className="brand-mark" src="/favicon.svg" alt="" width={18} height={18} />
        Black-Bar
      </div>
      <div className="doc-name" title={meta.filename}>
        <IconFile size={14} />
        <span className="doc-file">{meta.filename}</span>
        <span className="doc-pages">{meta.page_count} page{meta.page_count === 1 ? '' : 's'}</span>
      </div>

      <ol className="flow" aria-label="Redaction progress">
        <li className={`flow-step ${detectState}`}>
          <span className="flow-mark" aria-hidden="true">{detectState === 'done' ? <IconCheck size={12} /> : null}</span>
          Detect
        </li>
        <li className={`flow-step ${reviewState}`}>
          <span className="flow-mark" aria-hidden="true">{reviewState === 'done' ? <IconCheck size={12} /> : null}</span>
          Review
          {proposals.length > 0 && (
            <span className="flow-count">{decided}/{proposals.length}</span>
          )}
        </li>
        <li className={`flow-step ${exportState}`}>
          <span className="flow-mark" aria-hidden="true">{exportState === 'done' ? <IconCheck size={12} /> : null}</span>
          Export
        </li>
      </ol>

      <div className="topbar-actions">
        <span
          className="chip chip-local"
          title="Privacy: the review UI talks only to the localhost Black-Bar API. Capability status is separate."
        >
          <IconLock size={13} />
          Local only
        </span>

        {config && (
          <div className="env-chip-wrap">
            <button
              type="button"
              className={`chip env-chip ${env.tone}`}
              aria-expanded={envOpen}
              aria-controls="env-detail"
              aria-label={`Local tools: ${env.label}`}
              title={env.label}
              onClick={() => setEnvOpen((v) => !v)}
            >
              {env.tone === 'ok' ? <IconDot size={12} /> : <IconAlert size={13} />}
              {envShort}
            </button>
            {envOpen && (
              <div id="env-detail" className="env-detail" role="region" aria-label="Capability details">
                <p className="env-detail-title">{env.label}</p>
                <ul>
                  {env.detail.map((line) => (
                    <li key={line}>{line}</li>
                  ))}
                </ul>
                <p className="env-doctor-hint">
                  Exact check: run <code>redactor doctor</code> in the project venv, fix missing tools,
                  then restart the Black-Bar app so config reloads.
                </p>
              </div>
            )}
          </div>
        )}

        <span className="topbar-divider" aria-hidden="true" />

        <button
          type="button"
          className={hasResults ? 'on-ink detect' : 'on-ink detect primary'}
          onClick={() => startDetection('standard')}
          disabled={running || !!busy}
          title="Standard detection: regex, contract structure, and local NER. High precision. Nothing leaves this machine."
        >
          <span>{detectLabel}</span>
        </button>

        <button
          type="button"
          className="on-ink"
          onClick={() => startDetection('thorough')}
          disabled={running || !!busy}
          title={
            hasExtras
              ? 'Thorough: look harder with extra local detectors (e.g. GLiNER). May flag more noise — review carefully.'
              : 'Thorough: look harder. Extra local detectors (GLiNER/Presidio) are optional — install for more coverage.'
          }
        >
          <IconFindMore size={14} />
          <span>Find more</span>
        </button>

        <button
          type="button"
          className="on-ink ghost"
          onClick={newDocument}
          disabled={running || !!busy}
          title="Leave this document and upload another"
        >
          <IconPlus size={14} />
          <span>New</span>
        </button>
      </div>
    </header>
  )
}

type StepState = 'todo' | 'active' | 'done'
