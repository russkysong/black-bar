import { renderToStaticMarkup } from 'react-dom/server'
import { afterEach, expect, it, vi } from 'vitest'
import { TopBar, environmentSummary } from './TopBar'
import { useStore } from '../state/store'

vi.mock('../state/store', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../state/store')>()
  return {
    ...actual,
    useStore: Object.assign(
      (selector: (state: import('../state/store').AppState) => unknown) => selector(actual.useStore.getState()),
      actual.useStore,
    ),
  }
})

afterEach(() => { vi.restoreAllMocks(); useStore.setState(useStore.getInitialState(), true) })

it('splits privacy from capability and warns when legacy conversion is missing', () => {
  const env = environmentSummary({ ocr: true, tesseract: true, libreoffice: false })
  expect(env.label).toContain('OCR ready')
  expect(env.label).toContain('legacy conversion unavailable')
  expect(env.tone).toBe('warn')
  expect(env.label).not.toMatch(/^Local/)
})

it('says LibreOffice is turned off, not missing, when the crash guard holds it', () => {
  const env = environmentSummary({ ocr: true, tesseract: true, libreoffice: false, libreoffice_crash_guard: true })
  expect(env.label).toBe('OCR ready · legacy conversion off')
  expect(env.tone).toBe('warn')
  expect(env.detail[0]).toContain('installed but turned off')
  expect(env.detail[0]).toContain('REDACTOR_PROOF_APP_CONVERTERS=true')
  expect(env.detail.join(' ')).not.toContain('LibreOffice missing')
})

it('does not use a blanket green Local · ready label', () => {
  const env = environmentSummary({ ocr: true, tesseract: true, libreoffice: true })
  expect(env.label).toBe('OCR ready · legacy conversion ready')
  expect(env.tone).toBe('ok')
  expect(env.label).not.toContain('Local · ready')
})

it('demotes Re-detect from primary after results exist (style lives on the viewer)', () => {
  useStore.setState({
    meta: {
      id: 'abc',
      filename: 'contract.pdf',
      page_count: 1,
      page_sizes: [[612, 792]],
      sha256: '0'.repeat(64),
      scanned_pages: [],
      kind: 'pdf',
    },
    config: { tools: { ocr: true, tesseract: true, libreoffice: true } },
    detection: {
      status: 'done',
      done_chunks: 0,
      total_chunks: 0,
      warnings: [],
      error: null,
    },
    proposals: [{
      id: 'p1',
      status: 'accepted',
      boxes: [{ page: 0, x0: 0, y0: 0, x1: 10, y1: 10 }],
      span: {
        start: 0, end: 4, text: 'Acme', category: 'org',
        confidence: 0.9, sources: ['ner'], sensitivity: 'medium',
      },
      replacement: null,
    }],
  })
  const html = renderToStaticMarkup(<TopBar />)
  expect(html).toContain('Local only')
  expect(html).toContain('Re-detect')
  expect(html).not.toContain('Preview')
  const redetectIdx = html.indexOf('>Re-detect<')
  const beforeRe = html.slice(Math.max(0, redetectIdx - 80), redetectIdx)
  expect(beforeRe).not.toContain('primary')
})
