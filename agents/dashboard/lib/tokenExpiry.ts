// When does the dashboard's own login token run out? Reads the date only; core still checks the signature.
export const WARN_DAYS = 7
const DAY_MS = 86_400_000

export type TokenExpiry =
  | { state: 'none' | 'unknown' }
  | { state: 'ok' | 'soon' | 'expired'; expiresAt: string; daysLeft: number }

export function tokenExpiry(token: string, now: number = Date.now()): TokenExpiry {
  if (!token) return { state: 'none' }
  try {
    const claims = JSON.parse(Buffer.from(token.split('.')[1], 'base64url').toString('utf-8'))
    const expMs = typeof claims?.exp === 'number' ? claims.exp * 1000 : NaN
    const expiresAt = new Date(expMs).toISOString() // throws when there is no usable date
    const left = expMs - now
    const state = left <= 0 ? 'expired' : left <= WARN_DAYS * DAY_MS ? 'soon' : 'ok'
    return { state, expiresAt, daysLeft: Math.max(0, Math.floor(left / DAY_MS)) }
  } catch {
    return { state: 'unknown' }
  }
}
