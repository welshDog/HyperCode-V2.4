'use client'

import React, { useEffect, useState } from 'react'
import type { TokenExpiry } from '@/lib/tokenExpiry'

const HIDE_KEY = 'hc-token-notice-hidden-on'
const CHECK_EVERY_MS = 60 * 60 * 1000

const today = (): string => new Date().toDateString()

function hiddenOn(): string | null {
  try {
    return localStorage.getItem(HIDE_KEY)
  } catch {
    return null
  }
}

// One calm line, only in the token's last week. It can be hidden for the day, but not once it has expired.
export function TokenExpiryNotice(): React.JSX.Element | null {
  const [status, setStatus] = useState<TokenExpiry | null>(null)
  const [hidden, setHidden] = useState<string | null>(null)

  useEffect(() => {
    let live = true
    const check = async (): Promise<void> => {
      try {
        const res = await fetch('/api/token-status', { cache: 'no-store' })
        if (!res.ok) return
        const next = (await res.json()) as TokenExpiry
        if (!live) return
        setStatus(next)
        setHidden((h) => hiddenOn() ?? h)
      } catch {
        // Dashboard unreachable: other panels already say so.
      }
    }
    void check()
    const timer = setInterval(() => void check(), CHECK_EVERY_MS)
    return () => {
      live = false
      clearInterval(timer)
    }
  }, [])

  if (!status || (status.state !== 'soon' && status.state !== 'expired')) return null
  const expired = status.state === 'expired'
  if (!expired && hidden === today()) return null

  const { daysLeft } = status
  const when = daysLeft === 0 ? 'within a day' : `in ${daysLeft} day${daysLeft === 1 ? '' : 's'}`
  const date = new Date(status.expiresAt).toLocaleString([], { day: 'numeric', month: 'long', hour: '2-digit', minute: '2-digit' })

  const hide = (): void => {
    setHidden(today())
    try {
      localStorage.setItem(HIDE_KEY, today())
    } catch {
      // Storage blocked: stays hidden until the page reloads.
    }
  }

  return (
    <div
      role="status"
      data-testid="token-expiry-notice"
      className="panic-notice"
      style={{ borderColor: expired ? 'var(--status-error)' : 'var(--status-warning)' }}
    >
      <p>
        {expired ? (
          <>🔑 <strong>The dashboard login token has expired</strong> ({date}). Some panels will be empty.</>
        ) : (
          <>🔑 <strong>The dashboard login token runs out {when}</strong> ({date}).</>
        )}{' '}
        To fix it, ask Claude: “renew the dashboard login token”.{' '}
        {!expired && <button type="button" className="btn" onClick={hide}>Hide for today</button>}
      </p>
    </div>
  )
}
