import { create } from 'zustand'
import { api, ApiError } from '../api/client'
import { legacyFormatMessage, userFacingApiError } from '../lib/uploadError'
import type {
  ConfigResponse, DetectionLevel, DetectionState, DocumentMeta, ExportMode,
  ExportRefusal, ExportResponse, Proposal, ProposalStatus, RedactionBox,
} from '../types'

const POLL_MS = 750

export interface AppState {
  view: 'upload' | 'review'
  docId: string | null
  meta: DocumentMeta | null
  detection: DetectionState | null
  proposals: Proposal[]
  selectedId: string | null
  scrollTarget: { proposalId?: string; page?: number; nonce: number } | null
  previewUrl: string | null
  previewStale: boolean
  exportInfo: ExportResponse | null
  exportRefusal: ExportRefusal | null
  config: ConfigResponse | null
  busy: string | null
  pendingReviewChanges: number
  error: string | null
  /** Short transient notice (e.g. session restored). */
  notice: string | null
  /** Bumped on each blocked manual-box draw on a non-PDF doc — the
   * search-and-redact input focuses itself when this changes. */
  officeDrawAttempt: number
  noteOfficeDrawAttempt: () => void
  /** Wall-clock ms when the current detection job started (for progress UI). */
  detectionStartedAt: number | null
  /** Rough expected duration in seconds for the current detection job. */
  detectionEstimateSec: number | null
  uploadDocument: (file: File) => Promise<void>
  restoreSession: (docId: string) => Promise<boolean>
  newDocument: () => Promise<void>
  /** Run detection. Default standard (high precision). Thorough is opt-in. */
  startDetection: (level?: DetectionLevel) => Promise<void>
  searchAndRedact: (text: string, replacement?: string) => Promise<number>
  watchlist: string[]
  loadWatchlist: () => Promise<void>
  saveWatchlist: (terms: string[]) => Promise<void>
  addWatchTerm: (term: string) => Promise<void>
  exportMode: ExportMode
  setExportMode: (mode: ExportMode) => void
  /** proposal id → alias / pseudonym text for the main-viewer overlay */
  styleLabels: Record<string, string>
  refreshStyleLabels: () => Promise<void>
  setReplacement: (id: string, replacement: string) => Promise<void>
  select: (id: string | null) => void
  scrollTo: (id: string) => void
  /** Scroll/select a page in the viewer even when it has no proposals. */
  scrollToPage: (page: number) => void
  setStatus: (id: string, status: ProposalStatus) => Promise<void>
  // Same as setStatus, but applies to EVERY occurrence of the same detected
  // text (a name redacted once is redacted everywhere). Manual boxes (no text)
  // fall back to a single update.
  setStatusForName: (id: string, status: ProposalStatus) => Promise<void>
  setStatusBulk: (ids: string[], status: ProposalStatus) => Promise<void>
  updateBoxes: (id: string, boxes: RedactionBox[]) => Promise<void>
  removeProposal: (id: string) => Promise<void>
  addBox: (box: RedactionBox) => Promise<void>
  makePreview: () => Promise<void>
  doExport: (acknowledgeScanned?: boolean, requireAllReviewed?: boolean) => Promise<void>
  loadConfig: () => Promise<void>
  clearError: () => void
  clearNotice: () => void
}

export const useStore = create<AppState>((set, get) => {
  let pollTimer: ReturnType<typeof setInterval> | null = null
  let reviewRevision = 0

  const invalidateExport = () => {
    reviewRevision += 1
    set({ exportInfo: null, exportRefusal: null, previewStale: true })
  }
  const beginReviewChange = () => {
    invalidateExport()
    set((s) => ({ pendingReviewChanges: s.pendingReviewChanges + 1 }))
  }
  const endReviewChange = () =>
    set((s) => ({ pendingReviewChanges: Math.max(0, s.pendingReviewChanges - 1) }))

  const stopPolling = () => {
    if (pollTimer) clearInterval(pollTimer)
    pollTimer = null
  }

  const refreshProposals = async () => {
    const { docId } = get()
    if (!docId) return
    const { proposals } = await api.proposals(docId)
    set({ proposals })
    void get().refreshStyleLabels()
  }

  const fail = (e: unknown) =>
    set({
      error: userFacingApiError(e instanceof Error ? e.message : String(e)),
      busy: null,
    })

  return {
    view: 'upload',
    docId: null,
    meta: null,
    detection: null,
    proposals: [],
    selectedId: null,
    scrollTarget: null,
    previewUrl: null,
    previewStale: true,
    exportInfo: null,
    exportRefusal: null,
    config: null,
    busy: null,
    pendingReviewChanges: 0,
    error: null,
    notice: null,
    officeDrawAttempt: 0,
    detectionStartedAt: null,
    detectionEstimateSec: null,

    clearError: () => set({ error: null, exportRefusal: null }),
    clearNotice: () => set({ notice: null }),

    noteOfficeDrawAttempt: () => {
      const kind = get().meta?.kind
      set((s) => ({
        officeDrawAttempt: s.officeDrawAttempt + 1,
        notice:
          `Manual boxes can't be applied to ${(kind ?? 'this').toUpperCase()} output — ` +
          'type the text in “Redact every occurrence of…” instead.',
      }))
    },

    uploadDocument: async (file) => {
      // Legacy formats need LibreOffice to convert. When it cannot run here,
      // say which format it is and how to convert it instead of uploading.
      const legacy = get().config?.tools?.libreoffice === false ? legacyFormatMessage(file.name) : null
      if (legacy) {
        set({ error: legacy, notice: null })
        return
      }
      set({
        busy: 'Uploading…',
        error: null,
        notice: null,
        detectionStartedAt: null,
        detectionEstimateSec: null,
      })
      try {
        const doc = await api.upload(file)
        // The session is restorable: a refresh (or another tab) lands back
        // in this review via the hash.
        window.location.hash = doc.meta.id
        const estimate = estimateDetectSeconds(doc.meta.page_count, 'standard')
        set({
          view: 'review',
          docId: doc.meta.id,
          meta: doc.meta,
          detection: {
            ...doc.detection,
            status: 'running',
            done_chunks: 0,
            total_chunks: 0,
            error: null,
            level: 'standard',
          },
          proposals: [],
          selectedId: null,
          previewUrl: null,
          previewStale: true,
          exportInfo: null,
          exportRefusal: null,
          busy: null,
          // Start the clock as soon as upload finishes — scan begins next.
          detectionStartedAt: Date.now(),
          detectionEstimateSec: estimate,
        })
        // Auto-scan: Standard (high precision). Thorough is opt-in via Find more.
        await get().startDetection('standard')
      } catch (e) {
        fail(e)
      }
    },

    restoreSession: async (docId) => {
      try {
        const doc = await api.getDocument(docId)
        const { proposals } = await api.proposals(docId)
        set({
          view: 'review',
          docId,
          meta: doc.meta,
          detection: doc.detection,
          proposals,
          selectedId: null,
          previewUrl: null,
          previewStale: true,
          exportInfo: null,
          styleLabels: {},
          notice: 'Session restored',
        })
        void get().refreshStyleLabels()
        return true
      } catch {
        window.location.hash = ''
        return false
      }
    },

    newDocument: async () => {
      invalidateExport()
      stopPolling()
      const { docId } = get()
      if (docId) {
        try {
          await api.deleteDocument(docId)
        } catch {
          /* still leave the UI; server wipe is best-effort */
        }
      }
      window.location.hash = ''
      set({
        view: 'upload',
        docId: null,
        meta: null,
        detection: null,
        proposals: [],
        selectedId: null,
        scrollTarget: null,
        previewUrl: null,
        previewStale: true,
        exportInfo: null,
        exportRefusal: null,
        styleLabels: {},
        exportMode: 'box',
        busy: null,
        error: null,
        notice: null,
        detectionStartedAt: null,
        detectionEstimateSec: null,
      })
    },

    watchlist: [],
    exportMode: 'box',
    styleLabels: {},
    setExportMode: (mode) => {
      if (mode !== get().exportMode) invalidateExport()
      set({ exportMode: mode })
      void get().refreshStyleLabels()
    },
    refreshStyleLabels: async () => {
      const { docId, exportMode } = get()
      if (!docId || exportMode === 'box') {
        set({ styleLabels: {} })
        return
      }
      try {
        const { labels } = await api.styleLabels(docId, exportMode)
        // Drop stale replies if the user switched mode mid-flight.
        if (get().docId !== docId || get().exportMode !== exportMode) return
        set({ styleLabels: labels })
      } catch {
        if (get().docId === docId && get().exportMode === exportMode) {
          set({ styleLabels: {} })
        }
      }
    },

    setReplacement: async (id, replacement) => {
      const { docId } = get()
      if (!docId) return
      beginReviewChange()
      const value = replacement.trim() || null
      set((s) => ({
        previewStale: true,
        proposals: s.proposals.map((p) => (p.id === id ? { ...p, replacement: value } : p)),
      }))
      try {
        // empty string clears the override back to the vault default
        await api.patchProposal(docId, id, { replacement })
        await get().refreshStyleLabels()
      } catch (e) {
        fail(e)
        await refreshProposals()
      } finally {
        endReviewChange()
      }
    },

    searchAndRedact: async (text, replacement) => {
      const { docId } = get()
      if (!docId) return 0
      beginReviewChange()
      try {
        const { proposals } = await api.redactText(docId, text, replacement)
        set((s) => ({
          previewStale: proposals.length > 0 ? true : s.previewStale,
          proposals: [...s.proposals, ...proposals],
        }))
        return proposals.length
      } catch (e) {
        fail(e)
        return 0
      } finally {
        endReviewChange()
      }
    },

    loadWatchlist: async () => {
      try {
        const { terms } = await api.getWatchlist()
        set({ watchlist: terms })
      } catch { /* non-critical */ }
    },

    saveWatchlist: async (terms) => {
      try {
        const saved = await api.putWatchlist(terms)
        set({ watchlist: saved.terms })
      } catch (e) {
        fail(e)
      }
    },

    addWatchTerm: async (term) => {
      const clean = term.trim()
      if (!clean) return
      await get().saveWatchlist([...get().watchlist, clean])
    },

    startDetection: async (level: DetectionLevel = 'standard') => {
      const { docId, meta, detectionStartedAt } = get()
      if (!docId) return
      invalidateExport()
      const estimate = estimateDetectSeconds(meta?.page_count ?? 1, level)
      set({
        error: null,
        // Keep an existing start time if upload already started the clock.
        detectionStartedAt: detectionStartedAt ?? Date.now(),
        detectionEstimateSec: estimate,
      })
      try {
        await api.startDetection(docId, level)
        set((s) => ({
          detection: {
            ...(s.detection as DetectionState),
            status: 'running',
            done_chunks: 0,
            total_chunks: 0,
            error: null,
            active_level: level,
          },
        }))
        stopPolling()
        pollTimer = setInterval(async () => {
          try {
            const job = await api.jobStatus(docId)
            set((s) => ({
              detection: {
                ...(s.detection as DetectionState),
                status: job.status as DetectionState['status'],
                // Chunk fields are deprecated / always 0 — keep zeros so no UI
                // can accidentally render a fake progress fraction.
                done_chunks: 0,
                total_chunks: 0,
                warnings: job.warnings,
                error: job.error,
                active_level: job.status === 'running' ? level : null,
              },
            }))
            if (job.status === 'done' || job.status === 'error') {
              stopPolling()
              if (job.status === 'done') {
                // OCR updates scanned-page metadata on the server. Refresh the
                // whole document snapshot so the scan warning cannot remain
                // stale while the proposals already show OCR results.
                const [doc, result] = await Promise.all([
                  api.getDocument(docId),
                  api.proposals(docId),
                ])
                const firstProposal = orderProposalsForReview(result.proposals)[0]
                set({
                  meta: doc.meta,
                  detection: doc.detection,
                  proposals: result.proposals,
                  selectedId: firstProposal?.id ?? null,
                  scrollTarget: firstProposal
                    ? { proposalId: firstProposal.id, nonce: Date.now() }
                    : null,
                })
                // Obvious hits (medium/high): accept immediately so review is
                // for weak/review-tier leftovers, not constant clicking.
                const autoIds = bulkAcceptable(result.proposals).map((p) => p.id)
                if (autoIds.length > 0) {
                  void get().setStatusBulk(autoIds, 'accepted')
                }
              }
              set({
                previewStale: true,
                detectionStartedAt: null,
                detectionEstimateSec: null,
              })
            }
          } catch {
            /* transient poll failure — keep polling */
          }
        }, POLL_MS)
      } catch (e) {
        set({ detectionStartedAt: null, detectionEstimateSec: null })
        fail(e)
      }
    },

    select: (id) => set({ selectedId: id }),

    scrollTo: (id) =>
      set({ selectedId: id, scrollTarget: { proposalId: id, nonce: Date.now() } }),

    scrollToPage: (page) => {
      const { proposals } = get()
      const hit = proposals.find(
        (p) => p.status !== 'rejected' && p.boxes.some((b) => b.page === page),
      )
      if (hit) {
        set({
          selectedId: hit.id,
          scrollTarget: { proposalId: hit.id, page, nonce: Date.now() },
        })
        return
      }
      set({ scrollTarget: { page, nonce: Date.now() } })
    },

    setStatus: async (id, status) => {
      const { docId } = get()
      if (!docId) return
      beginReviewChange()
      // Optimistic update; server is authoritative on failure.
      set((s) => ({
        previewStale: true,
        proposals: s.proposals.map((p) => (p.id === id ? { ...p, status } : p)),
      }))
      try {
        await api.patchProposal(docId, id, { status })
        await get().refreshStyleLabels()
      } catch (e) {
        fail(e)
        await refreshProposals()
      } finally {
        endReviewChange()
      }
    },

    setStatusForName: async (id, status) => {
      const { proposals, setStatus, setStatusBulk } = get()
      const text = proposals.find((p) => p.id === id)?.span?.text
      if (!text) return setStatus(id, status) // manual box / no text — single
      const ids = proposals.filter((p) => p.span?.text === text).map((p) => p.id)
      return ids.length > 1 ? setStatusBulk(ids, status) : setStatus(id, status)
    },

    setStatusBulk: async (ids, status) => {
      const { docId } = get()
      if (!docId || ids.length === 0) return
      beginReviewChange()
      set((s) => ({
        previewStale: true,
        proposals: s.proposals.map((p) => (ids.includes(p.id) ? { ...p, status } : p)),
      }))
      try {
        const { proposals } = await api.patchProposalsBulk(docId, ids, status)
        set({ proposals, previewStale: true })
        await get().refreshStyleLabels()
      } catch (e) {
        fail(e)
        await refreshProposals()
      } finally {
        endReviewChange()
      }
    },

    updateBoxes: async (id, boxes) => {
      const { docId } = get()
      if (!docId) return
      beginReviewChange()
      set((s) => ({
        previewStale: true,
        proposals: s.proposals.map((p) => (p.id === id ? { ...p, boxes } : p)),
      }))
      try {
        await api.patchProposal(docId, id, { boxes })
      } catch (e) {
        fail(e)
        await refreshProposals()
      } finally {
        endReviewChange()
      }
    },

    removeProposal: async (id) => {
      const { docId } = get()
      if (!docId) return
      beginReviewChange()
      set((s) => ({
        previewStale: true,
        selectedId: s.selectedId === id ? null : s.selectedId,
        proposals: s.proposals.filter((p) => p.id !== id),
      }))
      try {
        await api.deleteProposal(docId, id)
      } catch (e) {
        fail(e)
        await refreshProposals()
      } finally {
        endReviewChange()
      }
    },

    addBox: async (box) => {
      const { docId } = get()
      if (!docId) return
      beginReviewChange()
      try {
        const proposal = await api.addBox(docId, box)
        set((s) => ({
          previewStale: true,
          proposals: [...s.proposals, proposal],
          selectedId: proposal.id,
        }))
      } catch (e) {
        fail(e)
      } finally {
        endReviewChange()
      }
    },

    makePreview: async () => {
      const { docId, exportMode } = get()
      if (!docId) return
      set({ busy: 'Rendering redacted preview…', error: null })
      try {
        const { preview_url } = await api.makePreview(docId, exportMode)
        // Cache-bust: the URL is stable but the file changes.
        set({
          previewUrl: `${preview_url}${preview_url.includes('?') ? '&' : '?'}t=${Date.now()}`,
          previewStale: false,
          busy: null,
        })
      } catch (e) {
        fail(e)
      }
    },

    doExport: async (acknowledgeScanned = false, requireAllReviewed = true) => {
      const { docId, exportMode } = get()
      if (!docId) return
      if (get().pendingReviewChanges > 0) {
        set({ notice: 'Wait for review changes to finish saving, then export again.' })
        return
      }
      if (get().detection?.status === 'running' || get().detectionStartedAt) {
        set({ notice: 'Wait for detection to finish, then review its results before export.' })
        return
      }
      const revision = reviewRevision
      set({ busy: 'Exporting (verifying extraction safety)…', error: null, exportRefusal: null, exportInfo: null })
      try {
        const info = await api.exportDocument(
          docId,
          acknowledgeScanned,
          exportMode,
          requireAllReviewed,
        )
        if (get().docId !== docId) return
        if (reviewRevision !== revision) {
          set({ busy: null, notice: 'Review changed during export. Export again to include your changes.' })
          return
        }
        set({ exportInfo: info, busy: null })
      } catch (e) {
        if (get().docId !== docId) return
        if (e instanceof ApiError && e.refusal) {
          set({ exportRefusal: e.refusal, busy: null })
        } else {
          fail(e)
        }
      }
    },

    loadConfig: async () => {
      try {
        set({ config: await api.getConfig() })
      } catch (e) {
        fail(e)
      }
    },

  }
})

// --- pure helpers (unit-tested) ---

/** Page → non-rejected proposals that have a box on that page (O(proposals)). */
export function indexProposalsByPage(proposals: Proposal[]): Map<number, Proposal[]> {
  const byPage = new Map<number, Proposal[]>()
  for (const p of proposals) {
    if (p.status === "rejected") continue
    const seen = new Set<number>()
    for (const box of p.boxes) {
      if (seen.has(box.page)) continue
      seen.add(box.page)
      const list = byPage.get(box.page)
      if (list) list.push(p)
      else byPage.set(box.page, [p])
    }
  }
  return byPage
}

export function groupByCategory(proposals: Proposal[]): Map<string, Proposal[]> {
  const groups = new Map<string, Proposal[]>()
  for (const p of proposals) {
    const key = p.span?.category ?? 'manual'
    const list = groups.get(key) ?? []
    list.push(p)
    groups.set(key, list)
  }
  return groups
}

export interface DisplayProposal {
  proposal: Proposal
  occurrences: Proposal[]
  pageNumbers: number[]
}

export function groupProposalsForDisplay(proposals: Proposal[]): DisplayProposal[] {
  const grouped = new Map<string, DisplayProposal>()

  for (const proposal of proposals) {
    const key = proposal.span?.text
    if (!key) {
      grouped.set(proposal.id, {
        proposal,
        occurrences: [proposal],
        pageNumbers: proposal.boxes.map((box) => box.page + 1),
      })
      continue
    }

    const existing = grouped.get(key)
    if (existing) {
      existing.occurrences.push(proposal)
      existing.pageNumbers.push(...proposal.boxes.map((box) => box.page + 1))
      continue
    }

    grouped.set(key, {
      proposal,
      occurrences: [proposal],
      pageNumbers: proposal.boxes.map((box) => box.page + 1),
    })
  }

  return [...grouped.values()].map((item) => ({
    ...item,
    pageNumbers: [...new Set(item.pageNumbers)].sort((a, b) => a - b),
  }))
}

const STATUS_RANK: Record<ProposalStatus, number> = { proposed: 0, accepted: 1, rejected: 2 }
const SENSITIVITY_RANK: Record<string, number> = { review: 0, low: 1, high: 2, medium: 3 }

export function orderProposalsForReview(proposals: Proposal[]): Proposal[] {
  return [...proposals].sort((a, b) => (
    STATUS_RANK[a.status] - STATUS_RANK[b.status] ||
    (SENSITIVITY_RANK[a.span?.sensitivity ?? 'medium'] ?? 3) -
      (SENSITIVITY_RANK[b.span?.sensitivity ?? 'medium'] ?? 3) ||
    (a.span?.confidence ?? 1) - (b.span?.confidence ?? 1) ||
    (a.boxes[0]?.page ?? 0) - (b.boxes[0]?.page ?? 0) ||
    (a.span?.start ?? 0) - (b.span?.start ?? 0)
  ))
}

export function reviewCounts(proposals: Proposal[]) {
  return {
    total: proposals.length,
    accepted: proposals.filter((p) => p.status === 'accepted').length,
    rejected: proposals.filter((p) => p.status === 'rejected').length,
    pending: proposals.filter((p) => p.status === 'proposed').length,
  }
}

/** Fraction of proposals that have been accepted or rejected (0–1). */
export function reviewCompleteness(proposals: Proposal[]): number {
  const { total, pending } = reviewCounts(proposals)
  if (total === 0) return 0
  return (total - pending) / total
}

/**
 * Rough wall-clock estimate for a Detect job. Includes base overhead for model
 * warm-up (spaCy; GLiNER only on thorough) plus a per-page allowance.
 * Not a hard SLA — UI uses it for "about Xs remaining" copy only.
 */
export function estimateDetectSeconds(
  pageCount: number,
  level: DetectionLevel | string = 'standard',
): number {
  const pages = Math.max(1, pageCount)
  const thorough = level === 'thorough'
  // Standard: ~5s base + ~2s/page. Thorough: higher warm-up + slower pages.
  if (thorough) {
    return Math.max(12, Math.round(10 + pages * 3.5))
  }
  return Math.max(8, Math.round(5 + pages * 2))
}

// Spans eligible for bulk-accept: proposed, but not weak/review-tier. Low
// sensitivity spans are deliberately visible but should not disappear into a
// one-click bulk path.
export function bulkAcceptable(proposals: Proposal[]): Proposal[] {
  return proposals.filter((p) =>
    p.status === 'proposed' &&
    p.span?.sensitivity !== 'low' &&
    p.span?.sensitivity !== 'review'
  )
}
