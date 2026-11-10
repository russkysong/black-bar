import { renderToStaticMarkup } from 'react-dom/server'
import { afterEach, expect, it, vi } from 'vitest'
import { ExportPanel } from './ExportPanel'
import { useStore } from '../state/store'

// SSR normally uses Zustand's initial snapshot. Render the prepared review
// state so this test exercises the real export markup without a DOM shim.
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

vi.mock('./viewer/PreviewPdf', () => ({
  PreviewPdf: ({ url, zoom }: { url: string; zoom?: number }) => (
    <div className="preview-frame preview-pages" title="Redacted preview" data-zoom={zoom}>{url}</div>
  ),
}))

afterEach(() => { vi.restoreAllMocks(); useStore.setState(useStore.getInitialState(), true) })

it('offers a receipt while keeping original-bearing downloads behind acknowledgement', () => {
  useStore.setState({
    exportInfo: {
      extraction_safe: true, redacted_url: '/redacted.pdf', receipt_url: '/receipt.json',
      manifest_url: '/private-manifest.json', legend_url: '/private-legend.json', censored_url: null,
    },
  })
  const html = renderToStaticMarkup(<ExportPanel />)
  expect(html).toContain('href="/receipt.json"')
  expect(html).not.toContain('href="/private-manifest.json"')
  expect(html).not.toContain('href="/private-legend.json"')
  expect(html).toContain('manifest')
  expect(html).toContain('original')
  expect(html).not.toContain('extraction-safe ✓')
  expect(html).toContain('PDF proof')
  expect(html.toLowerCase()).not.toContain('censored office')
})

it('tells office exports to prefer the PDF over the censored office file', () => {
  useStore.setState({
    meta: {
      id: 'letter',
      filename: 'letter.docx',
      page_count: 1,
      page_sizes: [[612, 792]],
      sha256: '0'.repeat(64),
      scanned_pages: [],
      kind: 'docx',
    },
    exportInfo: {
      extraction_safe: true, redacted_url: '/redacted.pdf', receipt_url: '/receipt.json',
      manifest_url: '/private-manifest.json', legend_url: null, censored_url: '/censored.docx',
    },
  })
  const html = renderToStaticMarkup(<ExportPanel />)
  expect(html.toLowerCase()).toContain('censored office')
})

it('tells the reviewer to look for content that detection may have missed', () => {
  const html = renderToStaticMarkup(<ExportPanel />)
  expect(html).toContain('content that detection may have missed')
  expect(html).not.toContain('content detection may have missed')
})

it('renders the burned preview as pages, not a native PDF iframe', () => {
  useStore.setState({ previewUrl: '/preview.pdf' })
  const html = renderToStaticMarkup(<ExportPanel />)
  expect(html).not.toContain('<iframe')
  expect(html).toContain('preview-pages')
  expect(html).toContain('Redacted preview')
})

it('names no-detection and OCR-timeout recovery without telling the user to re-detect', () => {
  useStore.setState({
    meta: {
      id: 'abc',
      filename: 'scan.pdf',
      page_count: 1,
      page_sizes: [[612, 792]],
      sha256: '0'.repeat(64),
      scanned_pages: [{ page: 0, extractable_chars: 0, ocr_used: false, ocr_skip_reason: 'timeout' }],
      kind: 'pdf',
    },
    detection: {
      status: 'done',
      done_chunks: 0,
      total_chunks: 0,
      warnings: [],
      error: null,
    },
    proposals: [],
    exportRefusal: {
      code: 'scanned_pages',
      message: 'blocked',
      detail: 'blocked',
      leaks: [],
    },
  })
  const html = renderToStaticMarkup(<ExportPanel />)
  expect(html).toContain('No detections')
  expect(html).toContain('Detect already ran')
  expect(html).not.toContain('re-detect')
})

it('keeps long refusal text in the alert and marks it keyboard-focusable', () => {
  useStore.setState({
    exportRefusal: {
      code: 'verification_failed',
      message: 'x'.repeat(400),
      detail: 'x'.repeat(400),
      leaks: ['leftover-token-abcdefghijklmnopqrstuvwxyz'],
    },
  })
  const html = renderToStaticMarkup(<ExportPanel />)
  expect(html).toContain('role="alert"')
  expect(html).toContain('tabindex="-1"')
  expect(html).toContain('leftover-token-abcdefghijklmnopqrstuvwxyz')
})

it('does not describe the office review PDF as the original layout', () => {
  useStore.setState({
    meta: {
      id: 'deck',
      filename: 'deck.pptx',
      page_count: 1,
      page_sizes: [[612, 792]],
      sha256: '0'.repeat(64),
      scanned_pages: [],
      kind: 'pptx',
    },
  })
  const html = renderToStaticMarkup(<ExportPanel />)
  expect(html.toLowerCase()).toMatch(/not a page-faithful copy of the original layout/)
  expect(html.toLowerCase()).not.toMatch(/layout was preserved/)
})

it('warns when the preview no longer matches current review decisions', () => {
  useStore.setState({
    previewUrl: '/preview.pdf',
    previewStale: true,
  })
  const html = renderToStaticMarkup(<ExportPanel />)
  expect(html).toContain('stale — re-run Preview')
})

it('surfaces unresolved OCR pages before the first Export with separate review and risk checks', () => {
  useStore.setState({
    meta: {
      id: 'abc',
      filename: 'scan.pdf',
      page_count: 2,
      page_sizes: [[612, 792], [612, 792]],
      sha256: '0'.repeat(64),
      scanned_pages: [
        { page: 0, extractable_chars: 0, ocr_used: false, ocr_skip_reason: 'low_quality' },
        { page: 1, extractable_chars: 10, ocr_used: true },
      ],
      kind: 'pdf',
    },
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
      boxes: [{ page: 1, x0: 0, y0: 0, x1: 10, y1: 10 }],
      span: {
        start: 0, end: 4, text: 'Acme', category: 'org',
        confidence: 0.99, sources: ['ner'], sensitivity: 'high',
      },
      replacement: null,
    }],
  })
  const html = renderToStaticMarkup(<ExportPanel />)
  expect(html).toContain('Unresolved image-only')
  expect(html).toContain('I reviewed every listed page')
  expect(html).toContain('I accept residual OCR risk')
  expect(html).toContain('Export with scan risk')
  expect(html).toContain('disabled')
})
