/** Counsel-facing API errors. Keep backend leak/completeness strings in tests; do not show them here. */

const LEGACY_FORMATS: Record<string, { kind: string; app: string; targets: string }> = {
  doc: { kind: 'an older Word file (.doc)', app: 'Word', targets: '.docx or PDF' },
  hwp: { kind: 'an older Hangul file (.hwp)', app: 'Hancom Office (Hangul)', targets: '.hwpx, .docx or PDF' },
}

/** Plain steps for a legacy file this machine cannot convert; null for other files. */
export function legacyFormatMessage(fileName: string, tools: Record<string, boolean> = {}): string | null {
  const ext = fileName.toLowerCase().split('.').pop() ?? ''
  const format = LEGACY_FORMATS[ext]
  if (!format || !fileName.includes('.')) return null
  // hwpforge opens .hwp without LibreOffice.
  if (ext === 'hwp' && tools.hwp) return null
  return (
    `“${fileName}” is ${format.kind}. Black-Bar cannot open this format on this machine. ` +
    `Open it in ${format.app}, choose File → Save As, pick ${format.targets}, then choose the new file here.`
  )
}

export function userFacingApiError(message: string): string {
  const lower = message.toLowerCase()
  if (lower.includes('embedded visual')) {
    return (
      'This file includes pictures that the local PDF proof cannot keep, so Black-Bar refused it rather than drop those visuals. ' +
      'Export a PDF from the original app and drop that instead.'
    )
  }
  if (lower.includes('korean proof validation') || lower.includes('korean text could not be verified')) {
    return (
      'Black-Bar could not confirm that the Korean text is visible in the PDF proof, so it refused the file. ' +
      'Export a PDF from the original app and drop that instead.'
    )
  }
  if (lower.includes('macos sandbox') || lower.includes('libreoffice cannot run')) {
    return (
      'Black-Bar cannot convert this .doc file on this Mac. ' +
      'Save it as .docx or PDF in Word, then drop that file.'
    )
  }
  if (lower.includes('no pdf proof backend succeeded')) {
    return (
      'Black-Bar could not build a PDF proof of this file on this machine. ' +
      'Export a PDF from the original app and drop that instead.'
    )
  }
  return message
}
