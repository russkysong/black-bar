import { renderToStaticMarkup } from 'react-dom/server'
import { afterEach, expect, it, vi } from 'vitest'
import { UploadScreen } from './UploadScreen'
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

it('names LibreOffice legacy-format limits before file pick when LO is missing', () => {
  useStore.setState({
    config: { tools: { ocr: true, tesseract: true, libreoffice: false } },
  })
  const html = renderToStaticMarkup(<UploadScreen />)
  expect(html).toMatch(/\.doc/)
  expect(html).toMatch(/\.hwp/)
  expect(html).toMatch(/\.hwpx/)
  expect(html).toMatch(/\.docx|PDF/)
  expect(html).toContain('LibreOffice')
})

it('still warns when OCR is missing and does not stop at OCR-only copy', () => {
  useStore.setState({
    config: { tools: { ocr: false, tesseract: false, libreoffice: false } },
  })
  const html = renderToStaticMarkup(<UploadScreen />)
  expect(html).toContain('OCR missing')
  expect(html).toContain('LibreOffice')
  expect(html).toContain('redactor doctor')
})

it('disables file selection and announces progress while opening a document', () => {
  useStore.setState({ busy: 'Uploading…' })
  const html = renderToStaticMarkup(<UploadScreen />)
  expect(html).toMatch(/<button[^>]*disabled=""[^>]*aria-busy="true"/)
  expect(html).toMatch(/<input[^>]*type="file"[^>]*disabled=""/)
  expect(html).toContain('Opening your document…')
  expect(html).toContain('aria-live="polite"')
})
