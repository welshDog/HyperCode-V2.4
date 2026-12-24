'use client'

import React, { createContext, useContext, useEffect, useMemo, useRef, useState } from 'react'
import Link from 'next/link'
import { usePathname } from 'next/navigation'
import { NDToggle } from '@/components/ui/NDToggle'
import { CalmModeToggle } from '@/components/sensory/CalmModeToggle'
import { PanicButton, PanicNotice } from '@/components/crew/PanicControl'
import { FocusSessionControl } from '@/components/crew/FocusSessionControl'
import { useSensory } from '@/components/sensory/SensoryProvider'
import { ViewModeToggle, type ViewMode } from '@/components/shell/ViewModeToggle'
import { TokenExpiryNotice } from '@/components/shell/TokenExpiryNotice'
import { ToastProvider, useToast } from '@/components/ui/ToastProvider'

type ShellContextValue = {
  ndMode: string
  setNdMode: (mode: string) => void
  viewMode: ViewMode
  setViewMode: (mode: ViewMode) => void
}

const ShellContext = createContext<ShellContextValue | null>(null)

export function useShellContext(): ShellContextValue {
  const ctx = useContext(ShellContext)
  if (!ctx) throw new Error('ShellContext missing')
  return ctx
}

export const NAV_ITEMS: { href: string; label: string }[] = [
  { href: '/',        label: 'Hyper Station' },
  { href: '/ide',     label: '🏗️ Studio' },
  { href: '/agents',  label: 'Agents' },
  { href: '/mission', label: 'Mission' },
  { href: '/pattern-review', label: '🧪 Pattern Foundry' },
  { href: '/resources', label: '📊 Resources' },
  { href: '/control', label: '🎛️ Mission Control' },
  { href: '/flows',   label: '🕸️ Flows' },
  { href: '/mcp',     label: 'MCP' },
  { href: '/docker-zone', label: 'Docker Zone' },
  { href: '/health',  label: 'Health' },
  { href: '/sensory', label: 'Sensory settings' },
  { href: '/grafana', label: '📈 Grafana' },
]

// These pages already show their own <h1> (Docker Zone's is inside its embedded page).
const PAGES_WITH_OWN_H1 = new Set(['/pattern-review', '/resources', '/control', '/docker-zone'])

/** The page name for a screen-reader-only <h1>, or null when the page brings its own. */
export function getPageHeading(pathname: string): string | null {
  if (PAGES_WITH_OWN_H1.has(pathname)) return null
  const item = NAV_ITEMS.find((i) => i.href === pathname)
  // Drop the leading emoji, which a screen reader would read out before the name.
  return item ? item.label.replace(/^\P{L}+/u, '') : null
}

function getHyperBrainUrl(): string {
  if (process.env.NEXT_PUBLIC_HYPER_BRAIN_URL) return process.env.NEXT_PUBLIC_HYPER_BRAIN_URL
  if (typeof window !== 'undefined') {
    const host = window.location.hostname
    if (host === 'localhost' || host === '127.0.0.1') return `http://${host}:8100/ui`
  }
  return 'http://localhost:8100/ui'
}

// The Living Hub is hosted, not a container — so unlike Hyper Brain there is no
// localhost fallback to reach for. Env override stays, for a future custom domain.
function getUniverseUrl(): string {
  return process.env.NEXT_PUBLIC_UNIVERSE_URL || 'https://hyperfocus-universe-the-living-hub.vercel.app'
}

const INITIAL_LAST_SEEN_TIMESTAMP = Date.now()

export function AppShell({ children }: { children: React.ReactNode }): React.JSX.Element {
  const pathname = usePathname()
  // The legacy ND-mode toggle now reads/writes the Sensory Settings, so there is one source of truth.
  const { ndMode, setNdMode } = useSensory()
  const [viewMode, setViewMode] = useState<ViewMode>('grid')

  useEffect(() => {
    document.documentElement.setAttribute('data-nd-mode', ndMode)
  }, [ndMode])

  const ctx = useMemo(() => ({ ndMode, setNdMode, viewMode, setViewMode }), [ndMode, setNdMode, viewMode])

  return (
    <ShellContext.Provider value={ctx}>
      <ToastProvider>
        <AppShellInner
          pathname={pathname}
          ndMode={ndMode}
          setNdMode={setNdMode}
          viewMode={viewMode}
          setViewMode={setViewMode}
        >
          {children}
        </AppShellInner>
      </ToastProvider>
    </ShellContext.Provider>
  )
}

function BellIcon(): React.JSX.Element {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <path
        fill="currentColor"
        d="M12 22a2.5 2.5 0 0 0 2.45-2h-4.9A2.5 2.5 0 0 0 12 22Zm7-6V11a7 7 0 1 0-14 0v5l-2 2v1h18v-1l-2-2Zm-2 1H7V11a5 5 0 1 1 10 0v6Z"
      />
    </svg>
  )
}

function formatWhen(ts: number): string {
  try {
    return new Date(ts).toLocaleString([], { month: 'short', day: '2-digit', hour: '2-digit', minute: '2-digit' })
  } catch {
    return ''
  }
}

function AppShellInner({
  children,
  pathname,
  ndMode,
  setNdMode,
  viewMode,
  setViewMode,
}: {
  children: React.ReactNode
  pathname: string
  ndMode: string
  setNdMode: (mode: string) => void
  viewMode: ViewMode
  setViewMode: (mode: ViewMode) => void
}): React.JSX.Element {
  const { history, dismissHistory, clearHistory } = useToast()
  const [open, setOpen] = useState(false)
  const btnRef = useRef<HTMLButtonElement | null>(null)
  const panelRef = useRef<HTMLDivElement | null>(null)
  const closeRef = useRef<HTMLButtonElement | null>(null)
  const hyperBrainUrl = useMemo(() => getHyperBrainUrl(), [])
  const universeUrl = useMemo(() => getUniverseUrl(), [])

  const isMission = pathname === '/mission'
  const pageHeading = getPageHeading(pathname)
  
  // Track the most recent timestamp we have "seen"
  const [lastSeenTimestamp, setLastSeenTimestamp] = useState<number>(INITIAL_LAST_SEEN_TIMESTAMP)
  
  // Unread = items added after our lastSeenTimestamp
  const unreadCount = history.filter(t => t.createdAt > lastSeenTimestamp).length

  useEffect(() => {
    if (!open) return
    closeRef.current?.focus()
  }, [open])

  useEffect(() => {
    if (!open) return
    const onPointerDown = (e: PointerEvent) => {
      const target = e.target as Node | null
      if (!target) return
      if (panelRef.current?.contains(target)) return
      if (btnRef.current?.contains(target)) return
      setOpen(false)
    }
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key !== 'Escape') return
      e.preventDefault()
      setOpen(false)
      btnRef.current?.focus()
    }
    window.addEventListener('pointerdown', onPointerDown)
    window.addEventListener('keydown', onKeyDown)
    return () => {
      window.removeEventListener('pointerdown', onPointerDown)
      window.removeEventListener('keydown', onKeyDown)
    }
  }, [open])

  return (
    <div className="hc-app">
      <header className="hc-topbar">
        <div className="hc-topbar-left">
          <span className="hc-brand">
            <span className="hc-brand-mark">🦅</span>
            <span className="hc-brand-text">WelshDog HyperCode IDE</span>
          </span>
        </div>
        <div className="hc-topbar-right">
          <a className="btn" href={hyperBrainUrl} target="_blank" rel="noreferrer">
            🧠 Hyper Brain
          </a>
          <a
            className="btn"
            href={universeUrl}
            target="_blank"
            rel="noopener noreferrer"
            title="Every repo as a world — see what's burning bright and what quest is waiting"
          >
            🌌 Universe
            <span className="sr-only"> (opens the Living Hub in a new tab)</span>
          </a>
          <div className="hc-notify">
            <button
              ref={btnRef}
              className={`btn hc-notify-btn ${unreadCount > 0 ? 'has-unread' : ''}`}
              onClick={() => {
                setOpen((v) => {
                  const next = !v
                  if (next) setLastSeenTimestamp(Date.now())
                  return next
                })
              }}
              aria-label="Notification history"
              aria-haspopup="dialog"
              aria-expanded={open}
              title="Notifications"
            >
              <BellIcon />
              {unreadCount > 0 && <span className="hc-notify-badge" aria-label={`${unreadCount} unread notifications`}>{unreadCount > 9 ? '9+' : unreadCount}</span>}
            </button>
            {open && (
              <div ref={panelRef} className="pane hc-notify-panel" role="dialog" aria-label="Notification history">
                <div className="pane-header">
                  <span>Notifications</span>
                  <div style={{ display: 'inline-flex', gap: 6, alignItems: 'center' }}>
                    <button
                      className="btn"
                      onClick={() => clearHistory()}
                      disabled={history.length === 0}
                      aria-disabled={history.length === 0}
                    >
                      Clear
                    </button>
                    <button
                      ref={closeRef}
                      className="hc-toast-close"
                      onClick={() => setOpen(false)}
                      aria-label="Close notification history"
                    >
                      ×
                    </button>
                  </div>
                </div>
                <div className="pane-body hc-notify-body">
                  {history.length === 0 ? (
                    <div className="hc-notify-empty">No notifications yet</div>
                  ) : (
                    <ul className="hc-notify-list" role="list">
                      {history.map((t) => {
                        const tagClass = t.variant === 'success' ? 'healthy' : t.variant === 'error' ? 'error' : 'idle'
                        return (
                          <li key={t.id} className="hc-notify-item">
                            <div className="hc-notify-meta">
                              <span className={`tag ${tagClass}`}>{t.variant}</span>
                              <span className="hc-notify-time">{formatWhen(t.createdAt)}</span>
                            </div>
                            <div className="hc-notify-main">
                              <div className="hc-notify-title">{t.title}</div>
                              {t.message && <div className="hc-notify-msg">{t.message}</div>}
                              <div className="hc-notify-actions">
                                {t.action && (
                                  <Link
                                    className="hc-toast-action"
                                    href={t.action.href}
                                    prefetch={false}
                                    onClick={() => setOpen(false)}
                                  >
                                    {t.action.label}
                                  </Link>
                                )}
                                <button className="hc-toast-close" onClick={() => dismissHistory(t.id)} aria-label="Dismiss notification">
                                  ×
                                </button>
                              </div>
                            </div>
                          </li>
                        )
                      })}
                    </ul>
                  )}
                </div>
              </div>
            )}
          </div>
          <PanicButton />
          <FocusSessionControl />
          <CalmModeToggle />
          <NDToggle value={ndMode} onChange={setNdMode} />
          {isMission && <ViewModeToggle value={viewMode} onChange={setViewMode} />}
        </div>
      </header>

      <aside className="hc-sidebar" aria-label="Primary navigation">
        <nav className="hc-nav">
          {NAV_ITEMS.map((item) => {
            const active = pathname === item.href
            return (
              <Link
                key={item.href}
                href={item.href}
                prefetch={false}
                className={`hc-nav-item${active ? ' active' : ''}`}
              >
                {item.label}
              </Link>
            )
          })}
        </nav>
      </aside>

      <main className="hc-main" role="main">
        {pageHeading && <h1 className="sr-only">{pageHeading}</h1>}
        <TokenExpiryNotice />
        <PanicNotice />
        {children}
      </main>
    </div>
  )
}
