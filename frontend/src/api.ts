export type Ticket = {
  ticket_id: string
  title: string
  description: string
  requester: string
  status: string
  category?: string | null
  priority?: string | null
  created_at: string
  updated_at: string
}

export type Workflow = {
  thread_id: string
  ticket_id: string
  category: string
  priority: string
  retrieval_confidence: number
  resolution: string
  citations: string[]
  approval_pending: boolean
  action_executed: boolean
  final_response: string
}

export type WorkflowStatus = Record<string, unknown>

const API_URL = (import.meta.env.VITE_API_URL as string | undefined)?.replace(/\/$/, '')
  || 'http://localhost:8000'

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options?.headers,
    },
  })

  if (!response.ok) {
    const body = await response.json().catch(() => ({ detail: 'Request failed' }))
    throw new Error(typeof body.detail === 'string' ? body.detail : 'Request failed')
  }

  return response.json() as Promise<T>
}

export const api = {
  health: () => request<{ status: string; app: string }>('/health'),
  createTicket: (payload: { title: string; description: string; requester: string }) =>
    request<Ticket>('/tickets', { method: 'POST', body: JSON.stringify(payload) }),
  processTicket: (ticketId: string) =>
    request<Workflow>('/agent/process', { method: 'POST', body: JSON.stringify({ ticket_id: ticketId }) }),
  getStatus: (threadId: string) =>
    request<WorkflowStatus>(`/agent/status/${threadId}`),
  approve: (threadId: string, token: string, role: string) =>
    request<{ approved: boolean; action_executed: boolean; final_response: string }>(
      `/agent/approve/${threadId}`,
      {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}`, 'X-Approval-Role': role },
      },
    ),
  reject: (threadId: string, token: string, role: string) =>
    request<{ approved: boolean; action_executed: boolean; final_response: string }>(
      `/agent/reject/${threadId}`,
      {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}`, 'X-Approval-Role': role },
      },
    ),
}
