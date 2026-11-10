import { describe, expect, it } from 'vitest'
import { api, apiBase, ApiError, appToken, backendUrl } from './client'

describe('desktop API routing', () => {
  it('uses the packaged backend URL when Tauri passes one', () => {
    const base = apiBase('?bb_api=http://127.0.0.1:49152/api/v1/', '#bb_token=secret')

    expect(base).toBe('http://127.0.0.1:49152/api/v1')
    expect(appToken('', '#bb_token=secret')).toBe('secret')
    expect(backendUrl('/api/v1/documents/d1/file', base)).toBe(
      'http://127.0.0.1:49152/api/v1/documents/d1/file',
    )
  })

  it('keeps browser builds on same-origin API paths', () => {
    expect(apiBase('')).toBe('/api/v1')
    expect(backendUrl('/api/v1/config', '/api/v1')).toBe('/api/v1/config')
  })

  it('explains when the local API is not reachable', async () => {
    const originalFetch = globalThis.fetch
    globalThis.fetch = (() => Promise.reject(new TypeError('failed'))) as typeof fetch

    try {
      await api.getConfig()
      throw new Error('expected getConfig to fail')
    } catch (e) {
      expect(e).toBeInstanceOf(ApiError)
      expect((e as ApiError).status).toBe(0)
      expect((e as Error).message).toBe(
        'Local Blackbar API is not reachable. Start it with redactor serve, then reload.',
      )
    } finally {
      globalThis.fetch = originalFetch
    }
  })
})
