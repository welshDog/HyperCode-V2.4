import React from 'react'
import { render, screen, fireEvent } from '@testing-library/react'
import { describe, it, expect, vi, beforeAll } from 'vitest'

// jsdom doesn't implement scrollIntoView; StreamFeed calls it to follow the stream tail.
beforeAll(() => {
  Element.prototype.scrollIntoView = vi.fn()
})

const mockReset = vi.fn()

vi.mock('@/components/ui/ToastProvider', () => ({
  useToast: () => ({ toast: vi.fn() }),
}))

vi.mock('@/hooks/useStudioSession', () => ({
  useStudioSession: () => ({
    sessionId: 'cs_1',
    status: 'review',
    connected: false,
    stream: [],
    diff: 'diff --git a/x b/x\n+hi',
    mergeSha: null,
    error: null,
    startedAt: null,
    meta: {},
    start: vi.fn(),
    merge: vi.fn(),
    discard: vi.fn(),
    reset: mockReset,
    respondApproval: vi.fn(),
  }),
  pendingApprovals: () => [],
}))

import { StudioView } from './StudioView'

describe('StudioView "New task"', () => {
  it('resets the session and clears the old prompt text', () => {
    render(<StudioView />)

    const textarea = screen.getByLabelText('Task description')
    fireEvent.change(textarea, { target: { value: 'Add a rate limit to /events' } })
    expect(textarea).toHaveValue('Add a rate limit to /events')

    fireEvent.click(screen.getByRole('button', { name: /new task/i }))

    expect(mockReset).toHaveBeenCalledTimes(1)
    expect(textarea).toHaveValue('')
  })
})
