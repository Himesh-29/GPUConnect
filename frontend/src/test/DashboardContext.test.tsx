import { describe, it, expect, beforeEach, vi } from 'vitest'
import { render, screen, waitFor, act } from '@testing-library/react'
import { DashboardProvider, useDashboard } from '@/context/DashboardContext'
import { AuthProvider } from '@/context/AuthContext'
import React from 'react'
import axios from 'axios'

vi.mock('axios')

let mockWS: any
const MockWebSocket = vi.fn(function () {
  mockWS = {
    onopen: null as any,
    onmessage: null as any,
    onclose: null as any,
    close: vi.fn(),
    send: vi.fn(),
    readyState: 1,
  }
  return mockWS
}) as any
MockWebSocket.OPEN = 1
MockWebSocket.CLOSED = 3
MockWebSocket.CONNECTING = 0
MockWebSocket.CLOSING = 2
vi.stubGlobal('WebSocket', MockWebSocket)

const TestDashboardComponent = () => {
  const { stats, models, balance, recentJobs, loading } = useDashboard()
  return (
    <div>
      <div data-testid="loading">{loading ? 'loading' : 'ready'}</div>
      <div data-testid="stats">{stats?.active_nodes ?? 'no-stats'}</div>
      <div data-testid="models">{models.length}</div>
      <div data-testid="balance">{balance !== null ? balance : 'no-balance'}</div>
      <div data-testid="jobs">{recentJobs.length}</div>
    </div>
  )
}

describe('DashboardContext', () => {
  beforeEach(() => {
    localStorage.clear()
    vi.clearAllMocks()
    vi.mocked(axios.get).mockImplementation((url: string) => {
      if (url.includes('/api/computing/sessions/')) {
        return Promise.resolve({ data: [] })
      }
      return Promise.resolve({
        data: {
          id: 1, username: 'testuser',
          email: 'test@example.com', role: 'USER', wallet_balance: 50
        }
      })
    })
  })

  it('should provide dashboard context', () => {
    render(
      <AuthProvider>
        <DashboardProvider>
          <TestDashboardComponent />
        </DashboardProvider>
      </AuthProvider>
    )
    expect(screen.getByTestId('models')).toBeInTheDocument()
  })

  it('should initialize with loading state', () => {
    render(
      <AuthProvider>
        <DashboardProvider>
          <TestDashboardComponent />
        </DashboardProvider>
      </AuthProvider>
    )
    expect(screen.getByTestId('loading')).toHaveTextContent('loading')
  })

  it('should connect via WebSocket on mount', async () => {
    // DashboardProvider calls connect() in useEffect on mount
    // The connect() function calls `new WebSocket(url)` immediately (regardless of token)
    render(
      <AuthProvider>
        <DashboardProvider>
          <TestDashboardComponent />
        </DashboardProvider>
      </AuthProvider>
    )

    await waitFor(() => {
      expect(MockWebSocket).toHaveBeenCalled()
    })
  })

  it('should update stats, models, balance, and jobs from WebSocket messages', async () => {
    render(
      <AuthProvider>
        <DashboardProvider>
          <TestDashboardComponent />
        </DashboardProvider>
      </AuthProvider>
    )

    await waitFor(() => {
      expect(MockWebSocket).toHaveBeenCalled()
    })

    act(() => {
      mockWS.onopen?.()
      mockWS.onmessage?.({
        data: JSON.stringify({
          type: 'stats_update',
          stats: { active_nodes: 5, completed_jobs: 20, available_models: 2 },
        }),
      })
      mockWS.onmessage?.({
        data: JSON.stringify({
          type: 'models_update',
          models: [{ name: 'llama3.2:latest', num_providers: 2 }, { name: 'mistral:7b', num_providers: 1 }],
        }),
      })
      mockWS.onmessage?.({
        data: JSON.stringify({
          type: 'balance_update',
          balance: 99.5,
        }),
      })
      mockWS.onmessage?.({
        data: JSON.stringify({
          type: 'jobs_update',
          jobs: [{ id: 1, status: 'COMPLETED' }],
        }),
      })
    })

    expect(screen.getByTestId('loading')).toHaveTextContent('ready')
    expect(screen.getByTestId('stats')).toHaveTextContent('5')
    expect(screen.getByTestId('models')).toHaveTextContent('2')
    expect(screen.getByTestId('balance')).toHaveTextContent('99.5')
    expect(screen.getByTestId('jobs')).toHaveTextContent('1')
  })

  it('should have default empty values', () => {
    render(
      <AuthProvider>
        <DashboardProvider>
          <TestDashboardComponent />
        </DashboardProvider>
      </AuthProvider>
    )
    expect(screen.getByTestId('models')).toHaveTextContent('0')
    expect(screen.getByTestId('jobs')).toHaveTextContent('0')
  })
})
