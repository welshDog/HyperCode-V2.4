import { act, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const auth = vi.hoisted(() => ({ header: '' }))
vi.mock('@/lib/server-auth', () => ({ serviceAuthHeader: () => auth.header }))

import { GET } from '@/app/api/token-status/route'
import { TokenExpiryNotice } from '@/components/shell/TokenExpiryNotice'
import { tokenExpiry } from '@/lib/tokenExpiry'

const NOW = Date.parse('2027-01-10T12:00:00Z')
const DAY = 86_400_000
const b64 = (v: unknown) => Buffer.from(JSON.stringify(v)).toString('base64url')
const jwt = (claims: object) => `${b64({ alg: 'HS256' })}.${b64(claims)}.signature`
const expiring = (ms: number) => jwt({ sub: '1', exp: Math.floor((NOW + ms) / 1000) })

describe('tokenExpiry', () => {
  it('is quiet until 7 days are left', () => {
    expect(tokenExpiry(expiring(8 * DAY), NOW).state).toBe('ok')
    expect(tokenExpiry(expiring(7 * DAY), NOW)).toMatchObject({ state: 'soon', daysLeft: 7 })
  })

  it('says 0 days on the last day and expired at the exact end', () => {
    expect(tokenExpiry(expiring(DAY / 2), NOW)).toMatchObject({ state: 'soon', daysLeft: 0 })
    expect(tokenExpiry(expiring(0), NOW).state).toBe('expired')
    expect(tokenExpiry(expiring(-DAY), NOW).state).toBe('expired')
  })

  it('treats no token as off, and an unreadable one as unknown', () => {
    expect(tokenExpiry('', NOW)).toEqual({ state: 'none' })
    for (const bad of ['nonsense', 'a.b.c', jwt({ sub: '1' }), jwt({ exp: 'soon' }), `x.${b64(null)}.y`]) {
      expect(tokenExpiry(bad, NOW)).toEqual({ state: 'unknown' })
    }
  })
})

describe('GET /api/token-status', () => {
  it('returns the date but never the token or its claims', async () => {
    const token = jwt({ sub: 'owner-7', exp: Math.floor(Date.now() / 1000) + 3 * 86_400 })
    auth.header = `Bearer ${token}`
    const res = await GET()
    const text = await res.text()
    expect(JSON.parse(text)).toMatchObject({ state: 'soon' })
    expect(text).not.toContain('owner-7')
    for (const part of token.split('.')) expect(text).not.toContain(part)
    expect(res.headers.get('cache-control')).toBe('no-store')
  })

  it('is off when no token is set', async () => {
    auth.header = ''
    expect(await (await GET()).json()).toEqual({ state: 'none' })
  })
})

describe('TokenExpiryNotice', () => {
  let reply: () => Promise<unknown>
  const show = async () => {
    const view = render(<TokenExpiryNotice />)
    await act(async () => { await vi.advanceTimersByTimeAsync(0) })
    return view
  }
  const answer = (body: object, ok = true) => { reply = async () => ({ ok, json: async () => ({ ...body }) }) }
  const expiresAt = new Date(NOW + 3 * DAY).toISOString()

  beforeEach(() => {
    vi.useFakeTimers()
    vi.setSystemTime(NOW)
    localStorage.clear()
    vi.stubGlobal('fetch', vi.fn(() => reply()))
  })
  afterEach(() => {
    vi.useRealTimers()
    vi.unstubAllGlobals()
  })

  it.each(['ok', 'none', 'unknown'])('shows nothing when the state is %s', async (state) => {
    answer({ state })
    expect((await show()).container).toBeEmptyDOMElement()
  })

  it('shows nothing when the check itself fails', async () => {
    answer({ state: 'expired' }, false)
    expect((await show()).container).toBeEmptyDOMElement()
    reply = async () => { throw new Error('offline') }
    expect((await show()).container).toBeEmptyDOMElement()
  })

  it.each([[3, 'in 3 days'], [1, 'in 1 day '], [0, 'within a day']])('with %i days left says "%s"', async (daysLeft, words) => {
    answer({ state: 'soon', daysLeft, expiresAt })
    await show()
    expect(screen.getByRole('status').textContent).toContain(words)
    expect(screen.getByRole('status').textContent).toContain('renew the dashboard login token')
  })

  it('hides for today, then comes back tomorrow', async () => {
    answer({ state: 'soon', daysLeft: 3, expiresAt })
    const first = await show()
    fireEvent.click(screen.getByRole('button', { name: 'Hide for today' }))
    expect(first.container).toBeEmptyDOMElement()
    first.unmount()
    const again = await show()
    expect(again.container).toBeEmptyDOMElement()
    await act(async () => { await vi.advanceTimersByTimeAsync(DAY) })
    expect(screen.getByRole('status')).toBeInTheDocument()
  })

  it('cannot be hidden once expired, even if hidden earlier today', async () => {
    answer({ state: 'soon', daysLeft: 0, expiresAt })
    await show()
    fireEvent.click(screen.getByRole('button', { name: 'Hide for today' }))
    answer({ state: 'expired', expiresAt })
    await act(async () => { await vi.advanceTimersByTimeAsync(3_600_000) })
    expect(screen.getByRole('status').textContent).toContain('has expired')
    expect(screen.queryByRole('button')).toBeNull()
  })

  it('still works when browser storage is blocked', async () => {
    vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => { throw new Error('blocked') })
    vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => { throw new Error('blocked') })
    answer({ state: 'soon', daysLeft: 3, expiresAt })
    const view = await show()
    fireEvent.click(screen.getByRole('button', { name: 'Hide for today' }))
    expect(view.container).toBeEmptyDOMElement()
    vi.restoreAllMocks()
  })
})
