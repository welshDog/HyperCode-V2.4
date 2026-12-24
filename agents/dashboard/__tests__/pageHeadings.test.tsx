import { readFileSync } from 'node:fs'
import path from 'node:path'
import React from 'react'
import { render, screen } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

const nav = vi.hoisted(() => ({ pathname: '/' }))
vi.mock('next/navigation', () => ({ usePathname: () => nav.pathname }))

import { SensoryProvider } from '@/components/sensory/SensoryProvider'
import { AppShell, NAV_ITEMS, getPageHeading } from '@/components/shell/AppShell'

const root = path.resolve(__dirname, '..')
const pageSource = (href: string): string => readFileSync(path.join(root, 'app', href, 'page.tsx'), 'utf8')

describe('page headings and landmarks', () => {
  beforeEach(() => {
    vi.stubGlobal('fetch', vi.fn(() => new Promise(() => {})))
  })

  it.each(NAV_ITEMS.map((i) => i.href))('%s has exactly one source of a main heading', (href) => {
    const own = href === '/docker-zone'
      ? readFileSync(path.join(root, 'public/hypercode-docker-dashboard.html'), 'utf8')
      : pageSource(href)
    expect((own.match(/<h1[ >]/g) ?? []).length + (getPageHeading(href) ? 1 : 0)).toBe(1)
  })

  it.each(NAV_ITEMS.map((i) => i.href))('%s does not add a second <main> inside the shell', (href) => {
    expect(pageSource(href)).not.toMatch(/<main[ >]/)
  })

  it('names the embedded Docker page landmark, so it is not confused with the shell', () => {
    const html = readFileSync(path.join(root, 'public/hypercode-docker-dashboard.html'), 'utf8')
    expect(html).toMatch(/<main[^>]*aria-label="[^"]+"/)
  })

  it('reads the page name without the menu emoji, and adds nothing for unknown pages', () => {
    expect(getPageHeading('/ide')).toBe('Studio')
    expect(getPageHeading('/')).toBe('Hyper Station')
    expect(getPageHeading('/nope')).toBeNull()
  })

  it('puts the heading first inside the one main area', () => {
    nav.pathname = '/health'
    render(<SensoryProvider><AppShell><p>content</p></AppShell></SensoryProvider>)
    const heading = screen.getByRole('heading', { level: 1, name: 'Health' })
    expect(screen.getByRole('main').firstElementChild).toBe(heading)
  })

  it('leaves the heading to pages that bring their own', () => {
    nav.pathname = '/control'
    render(<SensoryProvider><AppShell><h1>Own</h1></AppShell></SensoryProvider>)
    expect(screen.getAllByRole('heading', { level: 1 })).toHaveLength(1)
  })
})
