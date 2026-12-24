import { useEffect, useState } from 'react'
import { api, type Ticket, type Workflow, type WorkflowStatus } from './api'
import './App.css'

const examples = [
  {
    label: 'Phishing compromise',
    title: 'Possible phishing compromise',
    description: 'A user entered credentials on a suspected phishing page.',
  },
  {
    label: 'VPN failure',
    title: 'Remote VPN authentication failure',
    description: 'Remote employee cannot authenticate to the VPN after a password reset.',
  },
  {
    label: 'Hardware issue',
    title: 'Office monitor flickering',
    description: 'The external monitor flickers and loses image intermittently.',
  },
]

function App() {
  const [health, setHealth] = useState('Checking')
  const [ticket, setTicket] = useState<Ticket | null>(null)
  const [workflow, setWorkflow] = useState<Workflow | null>(null)
  const [status, setStatus] = useState<WorkflowStatus | null>(null)
  const [title, setTitle] = useState(examples[0].title)
  const [description, setDescription] = useState(examples[0].description)
  const [requester, setRequester] = useState('employee@example.com')
  const [approvalToken, setApprovalToken] = useState('')
  const [approvalRole, setApprovalRole] = useState('support_approver')
  const [busy, setBusy] = useState(false)
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    api.health()
      .then((result) => setHealth(result.status === 'ok' ? 'Online' : 'Degraded'))
      .catch(() => setHealth('Offline'))
  }, [])

  const clearMessages = () => {
    setNotice('')
    setError('')
  }

  const submitTicket = async () => {
    clearMessages()
    setBusy(true)
    try {
      const created = await api.createTicket({ title, description, requester })
      setTicket(created)
      setWorkflow(null)
      setStatus(null)
      setNotice(`Ticket ${created.ticket_id} created successfully.`)
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not create ticket')
    } finally {
      setBusy(false)
    }
  }

  const processTicket = async () => {
    if (!ticket) return
    clearMessages()
    setBusy(true)
    try {
      const result = await api.processTicket(ticket.ticket_id)
      setWorkflow(result)
      setStatus(await api.getStatus(result.thread_id))
      setNotice(result.approval_pending
        ? 'Workflow paused: human approval is required.'
        : 'Workflow completed without a write action.')
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not process ticket')
    } finally {
      setBusy(false)
    }
  }

  const resolveApproval = async (decision: 'approve' | 'reject') => {
    if (!workflow) return
    clearMessages()
    setBusy(true)
    try {
      const result = decision === 'approve'
        ? await api.approve(workflow.thread_id, approvalToken, approvalRole)
        : await api.reject(workflow.thread_id, approvalToken, approvalRole)
      setStatus(await api.getStatus(workflow.thread_id))
      setWorkflow({ ...workflow, approval_pending: false, action_executed: result.action_executed })
      setNotice(result.approved
        ? `Approved. ${result.action_executed ? 'Write action executed.' : 'No write action was required.'}`
        : 'Rejected. No write action executed.')
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Approval request failed')
    } finally {
      setBusy(false)
    }
  }

  const refreshStatus = async () => {
    if (!workflow) return
    clearMessages()
    try {
      setStatus(await api.getStatus(workflow.thread_id))
      setNotice('Workflow status refreshed.')
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not refresh status')
    }
  }

  const selectExample = (index: number) => {
    setTitle(examples[index].title)
    setDescription(examples[index].description)
  }

  return (
    <main className="shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">O</div>
          <div>
            <strong>OpsPilot</strong>
            <span>Support Intelligence</span>
          </div>
        </div>

        <nav>
          <button className="nav-item active" type="button"><span>⌁</span> Operations</button>
          <button className="nav-item" type="button"><span>◫</span> Tickets</button>
          <button className="nav-item" type="button"><span>◇</span> Workflows</button>
          <button className="nav-item" type="button"><span>◎</span> Policies</button>
        </nav>

        <div className="sidebar-footer">
          <div className="health-dot" />
          <div>
            <strong>API Status</strong>
            <span>{health}</span>
          </div>
        </div>
      </aside>

      <section className="workspace">
        <header className="topbar">
          <div>
            <p className="eyebrow">Agentic support desk</p>
            <h1>Ticket operations</h1>
          </div>
          <div className={`status-pill ${health.toLowerCase()}`}>
            <span /> {health}
          </div>
        </header>

        {error && <div className="banner error"><strong>Error</strong><span>{error}</span></div>}
        {notice && <div className="banner success"><strong>Updated</strong><span>{notice}</span></div>}

        <div className="layout-grid">
          <section className="panel ticket-panel">
            <div className="panel-heading">
              <div>
                <p className="eyebrow">1 · Intake</p>
                <h2>Submit a support ticket</h2>
              </div>
              {ticket && <span className="ticket-chip">{ticket.ticket_id}</span>}
            </div>

            <div className="examples">
              {examples.map((example, index) => (
                <button type="button" key={example.label} onClick={() => selectExample(index)}>
                  {example.label}
                </button>
              ))}
            </div>

            <label>
              Ticket title
              <input value={title} onChange={(event) => setTitle(event.target.value)} />
            </label>
            <label>
              Description
              <textarea
                value={description}
                onChange={(event) => setDescription(event.target.value)}
                rows={5}
              />
            </label>
            <label>
              Requester
              <input value={requester} onChange={(event) => setRequester(event.target.value)} />
            </label>

            <button className="primary-button" type="button" onClick={submitTicket} disabled={busy}>
              {busy ? 'Working…' : 'Create ticket'} <span>→</span>
            </button>
          </section>

          <section className="panel workflow-panel">
            <div className="panel-heading">
              <div>
                <p className="eyebrow">2 · Analysis</p>
                <h2>Agent workflow</h2>
              </div>
              {workflow && <button className="ghost-button" type="button" onClick={refreshStatus}>Refresh</button>}
            </div>

            {!ticket && (
              <div className="empty-state">
                <div className="empty-orb">◇</div>
                <h3>Ready for intake</h3>
                <p>Create or select a ticket to begin agent analysis.</p>
              </div>
            )}

            {ticket && !workflow && (
              <div className="ticket-preview">
                <div className="preview-icon">{ticket.ticket_id.slice(-2)}</div>
                <div>
                  <span>{ticket.ticket_id}</span>
                  <h3>{ticket.title}</h3>
                  <p>{ticket.description}</p>
                </div>
                <button className="primary-button" type="button" onClick={processTicket} disabled={busy}>
                  Process with agent <span>→</span>
                </button>
              </div>
            )}

            {workflow && (
              <div className="workflow-content">
                <div className="metric-row">
                  <div className="metric">
                    <span>Category</span>
                    <strong>{workflow.category || 'General IT requests'}</strong>
                  </div>
                  <div className="metric">
                    <span>Priority</span>
                    <strong className={`priority ${workflow.priority.toLowerCase()}`}>
                      {workflow.priority || 'Medium'}
                    </strong>
                  </div>
                  <div className="metric">
                    <span>Retrieval confidence</span>
                    <strong>{Math.round(workflow.retrieval_confidence * 100)}%</strong>
                  </div>
                </div>

                <div className="recommendation">
                  <p className="eyebrow">Cited recommendation</p>
                  <h3>{workflow.resolution}</h3>
                  <div className="citations">
                    {workflow.citations.map((citation) => <span key={citation}>{citation}</span>)}
                  </div>
                </div>

                <div className="approval-card">
                  <div className="approval-heading">
                    <div className={`approval-icon ${workflow.approval_pending ? 'pending' : 'complete'}`}>
                      {workflow.approval_pending ? '!' : '✓'}
                    </div>
                    <div>
                      <p className="eyebrow">3 · Human control</p>
                      <h3>{workflow.approval_pending ? 'Approval required' : 'Workflow resolved'}</h3>
                    </div>
                  </div>

                  {workflow.approval_pending ? (
                    <>
                      <p className="approval-copy">
                        The agent will not execute a ticket write without explicit approval.
                      </p>
                      <div className="approval-fields">
                        <label>
                          Approval token
                          <input
                            type="password"
                            value={approvalToken}
                            onChange={(event) => setApprovalToken(event.target.value)}
                            placeholder="Enter demo token"
                          />
                        </label>
                        <label>
                          Role
                          <input value={approvalRole} onChange={(event) => setApprovalRole(event.target.value)} />
                        </label>
                      </div>
                      <div className="approval-actions">
                        <button className="reject-button" type="button" onClick={() => resolveApproval('reject')} disabled={busy}>Reject</button>
                        <button className="approve-button" type="button" onClick={() => resolveApproval('approve')} disabled={busy}>Approve action</button>
                      </div>
                    </>
                  ) : (
                    <p className="approval-copy">{workflow.final_response || 'No write action is pending.'}</p>
                  )}
                </div>

                {status && (
                  <details className="status-details">
                    <summary>Workflow state</summary>
                    <pre>{JSON.stringify(status, null, 2)}</pre>
                  </details>
                )}
              </div>
            )}
          </section>
        </div>
      </section>
    </main>
  )
}

export default App
