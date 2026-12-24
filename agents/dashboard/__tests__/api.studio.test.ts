// @vitest-environment node
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { NextRequest } from 'next/server'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

// coder-studio refuses any call without the shared key. That key lives in a secret file, so the
// environment variable is blank in the running dashboard.
describe('/api/studio key', () => {
  let dir: string
  let sent: Headers

  beforeEach(() => {
    dir = mkdtempSync(join(tmpdir(), 'studio-key-'))
    writeFileSync(join(dir, 'key'), 'from-file\n')
    vi.resetModules()
    vi.stubEnv('HYPERCODE_API_KEY', '')
    vi.stubEnv('API_KEY', '')
    vi.stubEnv('HYPERCODE_API_KEY_FILE', '')
    vi.stubGlobal('fetch', vi.fn(async (_url: string, init: RequestInit) => {
      sent = new Headers(init.headers)
      return new Response('{}', { status: 200 })
    }))
  })

  afterEach(() => {
    vi.unstubAllEnvs()
    vi.unstubAllGlobals()
    rmSync(dir, { recursive: true, force: true })
  })

  const ctx = { params: Promise.resolve({ path: ['sessions'] }) }
  const url = 'http://localhost/api/studio/sessions'
  const load = () => import('@/app/api/studio/[...path]/route')

  it('GET and POST send the key from the secret file', async () => {
    vi.stubEnv('HYPERCODE_API_KEY_FILE', join(dir, 'key'))
    const { GET, POST } = await load()
    await GET(new NextRequest(url), ctx)
    expect(sent.get('x-agent-key')).toBe('from-file')
    await POST(new NextRequest(url, { method: 'POST', body: '{}' }), ctx)
    expect(sent.get('x-agent-key')).toBe('from-file')
  })

  it('the file wins over the environment, as it does in coder-studio', async () => {
    vi.stubEnv('HYPERCODE_API_KEY_FILE', join(dir, 'key'))
    vi.stubEnv('HYPERCODE_API_KEY', 'from-env')
    await (await load()).GET(new NextRequest(url), ctx)
    expect(sent.get('x-agent-key')).toBe('from-file')
  })

  it('falls back to the environment when the file is missing', async () => {
    vi.stubEnv('HYPERCODE_API_KEY_FILE', join(dir, 'nope'))
    vi.stubEnv('HYPERCODE_API_KEY', 'from-env')
    await (await load()).GET(new NextRequest(url), ctx)
    expect(sent.get('x-agent-key')).toBe('from-env')
  })
})
