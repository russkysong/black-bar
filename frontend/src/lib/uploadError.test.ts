import { expect, it } from 'vitest'
import { legacyFormatMessage, userFacingApiError } from './uploadError'

it('does not show native-backend jargon for omitted embedded visuals', () => {
  const raw =
    'No PDF proof backend succeeded. native: native proof omits 1 embedded visual(s); a layout engine is required for this file'
  const text = userFacingApiError(raw)
  expect(text).toMatch(/pictures that the local PDF proof cannot keep/i)
  expect(text).not.toMatch(/backend/i)
  expect(text).not.toMatch(/native proof omits/i)
})

it('passes through unrelated errors', () => {
  expect(userFacingApiError('verification failed')).toBe('verification failed')
})

it('does not show tesseract jargon for Korean proof validation', () => {
  const raw =
    "Korean proof validation could not run safely: OCR quality is too low to detect safely (language kor, median confidence 45%). Choose the correct OCR language or use a clearer scan. No automatic proposals were created."
  const text = userFacingApiError(raw)
  expect(text).toMatch(/Korean text/i)
  expect(text).toMatch(/PDF proof/i)
  expect(text).not.toMatch(/median confidence/i)
  expect(text).not.toMatch(/language kor/i)
  expect(text).not.toMatch(/tesseract/i)
})

it('does not show sandbox crash jargon for legacy Word files', () => {
  const raw =
    'LibreOffice cannot run inside this macOS sandbox; converting would crash LibreOffice.app and show a system crash dialog. Run outside the sandbox to convert Office documents.'
  const text = userFacingApiError(raw)
  expect(text).toMatch(/\.doc/i)
  expect(text).not.toMatch(/sandbox/i)
  expect(text).not.toMatch(/crash dialog/i)
})

it('does not show backend jargon when a native HTML proof drops source text', () => {
  const raw = 'No PDF proof backend succeeded. native: proof omitted source text'
  const text = userFacingApiError(raw)
  expect(text).toMatch(/PDF proof/i)
  expect(text).not.toMatch(/omitted source text/i)
  expect(text).not.toMatch(/backend/i)
})

it('names legacy formats and how to convert them', () => {
  const doc = legacyFormatMessage('Contract.DOC')
  expect(doc).toMatch(/\.doc\)/)
  expect(doc).toMatch(/Word/)
  expect(doc).toMatch(/\.docx or PDF/)
  expect(legacyFormatMessage('계약서.hwp')).toMatch(/\.hwpx/)
  expect(legacyFormatMessage('계약서.hwp')).toMatch(/Hangul/)
  expect(legacyFormatMessage('a.hwpx')).toBeNull()
  expect(legacyFormatMessage('계약서.hwp', { hwp: true })).toBeNull()
  expect(legacyFormatMessage('a.doc', { hwp: true })).toMatch(/Word/)
  expect(legacyFormatMessage('a.docx')).toBeNull()
  expect(legacyFormatMessage('doc')).toBeNull()
})
