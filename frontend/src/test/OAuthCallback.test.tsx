import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { render, screen, act } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import axios from 'axios'
import { OAuthCallback } from '@/pages/OAuthCallback'
import { AuthProvider } from '@/context/AuthContext'

vi.mock('axios')

const mockNavigate = vi.fn()
vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual<typeof import('react-router-dom')>('react-router-dom')
  return {
    ...actual,
    useNavigate: () => mockNavigate,
  }
})

const renderOAuthCallback = () => {
  return render(
    <MemoryRouter>
      <AuthProvider>
        <OAuthCallback />
      </AuthProvider>
    </MemoryRouter>
  )
}

describe('OAuthCallback Page', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    localStorage.clear()
    vi.clearAllMocks()
    window.location.hash = ''
    vi.mocked(axios.get).mockResolvedValue({
      data: { id: 1, username: 'oauthuser', email: 'oauth@example.com', role: 'USER', wallet_balance: 100 }
    })
  })

  afterEach(() => {
    vi.useRealTimers()
    window.location.hash = ''
  })

  it('should show failure message and redirect to login when hash is empty', () => {
    renderOAuthCallback()

    expect(screen.getByText('Authentication failed. No credentials received.')).toBeInTheDocument()

    act(() => {
      vi.advanceTimersByTime(2000)
    })
    expect(mockNavigate).toHaveBeenCalledWith('/login')
  })

  it('should show failure message and redirect to login when access token is missing', () => {
    window.location.hash = '#error=access_denied'
    renderOAuthCallback()

    expect(screen.getByText('Authentication failed. Please try again.')).toBeInTheDocument()

    act(() => {
      vi.advanceTimersByTime(2000)
    })
    expect(mockNavigate).toHaveBeenCalledWith('/login')
  })

  it('should store access token, clear hash, and redirect to dashboard on success', async () => {
    const replaceStateSpy = vi.spyOn(window.history, 'replaceState')
    window.location.hash = '#access=oauth-jwt-123&refresh=oauth-ref-456'
    renderOAuthCallback()

    expect(screen.getByText('Success! Redirecting...')).toBeInTheDocument()
    expect(localStorage.getItem('token')).toBe('oauth-jwt-123')
    expect(replaceStateSpy).toHaveBeenCalledWith(null, '', '/oauth/callback')

    await act(async () => {
      vi.advanceTimersByTime(500)
      await Promise.resolve()
    })
    expect(mockNavigate).toHaveBeenCalledWith('/dashboard')
    replaceStateSpy.mockRestore()
  })
})
