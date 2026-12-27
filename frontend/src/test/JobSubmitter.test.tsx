import { describe, it, expect, beforeEach, vi } from 'vitest'
import { render, screen, waitFor, act } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import axios from 'axios'
import JobSubmitter from '@/components/JobSubmitter'
import { AuthProvider } from '@/context/AuthContext'
import { DashboardProvider } from '@/context/DashboardContext'

vi.mock('axios')

const mockWS = {
  onopen: null as any,
  onmessage: null as any,
  onclose: null as any,
  close: vi.fn(),
  send: vi.fn(),
  readyState: 1,
}
const MockWS = vi.fn(function () { return mockWS }) as any
MockWS.OPEN = 1
MockWS.CLOSED = 3
MockWS.CONNECTING = 0
MockWS.CLOSING = 2
vi.stubGlobal('WebSocket', MockWS)

const renderJobSubmitter = async () => {
  localStorage.setItem('token', 'test-token')
  vi.mocked(axios.get).mockImplementation((url: string) => {
    if (url.includes('/api/computing/sessions/')) {
      return Promise.resolve({ data: [] })
    }
    return Promise.resolve({
      data: {
        id: 1, username: 'testuser',
        email: 'test@example.com', role: 'USER', wallet_balance: 100
      }
    })
  })

  const result = render(
    <AuthProvider>
      <DashboardProvider>
        <JobSubmitter />
      </DashboardProvider>
    </AuthProvider>
  )

  // Wait for auth to finish loading
  await waitFor(() => {
    expect(screen.queryByText('Loading...')).not.toBeInTheDocument()
  })

  return result
}

describe('JobSubmitter Component', () => {
  beforeEach(() => {
    localStorage.clear()
    vi.clearAllMocks()
  })

  it('should render the job submitter card', async () => {
    await renderJobSubmitter()
    expect(screen.getByText('Submit a Job')).toBeInTheDocument()
  })

  it('should render prompt textarea', async () => {
    await renderJobSubmitter()
    expect(screen.getByPlaceholderText('Enter your prompt...')).toBeInTheDocument()
  })

  it('should have a submit button', async () => {
    await renderJobSubmitter()
    // When no models connected, button shows "No Nodes Connected"
    const btn = screen.getByRole('button')
    expect(btn).toBeInTheDocument()
  })

  it('should show model selector', async () => {
    await renderJobSubmitter()
    const select = screen.getByRole('combobox')
    expect(select).toBeInTheDocument()
  })

  it('should disable button when no models available', async () => {
    await renderJobSubmitter()
    const btn = screen.getByRole('button', { name: /No Nodes Connected/i })
    expect(btn).toBeDisabled()
  })

  it('should submit a job and display live running and completed status', async () => {
    vi.mocked(axios.post).mockResolvedValue({ data: { job_id: 42 } })
    const user = userEvent.setup()
    await renderJobSubmitter()

    act(() => {
      mockWS.onopen?.()
      mockWS.onmessage?.({
        data: JSON.stringify({
          type: 'models_update',
          models: [{ name: 'llama3.2:latest', num_providers: 2 }],
        }),
      })
    })

    expect(screen.getByText('1 model online')).toBeInTheDocument()

    await user.type(screen.getByPlaceholderText('Enter your prompt...'), 'Hello GPU')
    await user.click(screen.getByRole('button', { name: /Submit Job/i }))

    await waitFor(() => {
      expect(vi.mocked(axios.post)).toHaveBeenCalledWith(
        expect.stringContaining('/api/computing/submit-job/'),
        { prompt: 'Hello GPU', model: 'llama3.2:latest', stream: false },
        { headers: { Authorization: 'Bearer test-token' } }
      )
      expect(screen.getByText(/Job #42 submitted/i)).toBeInTheDocument()
    })

    act(() => {
      mockWS.onmessage?.({
        data: JSON.stringify({
          type: 'jobs_update',
          jobs: [{ id: 42, status: 'COMPLETED', result: { output: 'Distributed hello!' } }],
        }),
      })
    })

    expect(screen.getByText(/Job #42 completed/i)).toBeInTheDocument()
    expect(screen.getByText('Distributed hello!')).toBeInTheDocument()
  })

  it('should display error message when job submission fails', async () => {
    vi.mocked(axios.post).mockRejectedValue({
      response: { data: { error: 'Insufficient balance' } },
    })
    const user = userEvent.setup()
    await renderJobSubmitter()

    act(() => {
      mockWS.onopen?.()
      mockWS.onmessage?.({
        data: JSON.stringify({
          type: 'models_update',
          models: [{ name: 'llama3.2:latest', num_providers: 1 }],
        }),
      })
    })

    await user.type(screen.getByPlaceholderText('Enter your prompt...'), 'Test prompt')
    await user.click(screen.getByRole('button', { name: /Submit Job/i }))

    await waitFor(() => {
      expect(screen.getByText(/Error: Insufficient balance/i)).toBeInTheDocument()
    })
  })
})
