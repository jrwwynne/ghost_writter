import { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import ReactMarkdown from 'react-markdown'
import { jobsApi } from '../api/jobs'
import type { Job } from '../types/job'

export default function Review() {
  const { jobId } = useParams<{ jobId: string }>()
  const navigate = useNavigate()
  const [job, setJob] = useState<Job | null>(null)
  const [draft, setDraft] = useState<string | null>(null)
  const [comment, setComment] = useState('')
  const [feedback, setFeedback] = useState('')
  const [action, setAction] = useState<'approve' | 'reject' | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!jobId) return
    jobsApi.get(jobId).then(setJob).catch(console.error)

    // Attempt to load the edited draft via its pre-signed URL
    jobsApi.getOutputs(jobId).then(async (outputs) => {
      const url = outputs.edited_draft_url ?? outputs.draft_v1_url
      if (!url) return
      try {
        const res = await fetch(url)
        if (res.ok) setDraft(await res.text())
      } catch {
        // Draft may not be available — that's fine
      }
    })
  }, [jobId])

  async function handleApprove() {
    if (!jobId) return
    setLoading(true)
    setError(null)
    try {
      await jobsApi.approve(jobId, comment || undefined)
      navigate(`/jobs/${jobId}`)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Approval failed.')
    } finally {
      setLoading(false)
    }
  }

  async function handleReject() {
    if (!jobId || !feedback.trim()) return
    setLoading(true)
    setError(null)
    try {
      await jobsApi.reject(jobId, feedback)
      navigate(`/jobs/${jobId}`)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Rejection failed.')
    } finally {
      setLoading(false)
    }
  }

  if (!job) return <p style={{ color: '#6c757d' }}>Loading…</p>

  if (job.status !== 'awaiting_approval') {
    return (
      <div style={{ padding: '20px', background: '#fff3cd', borderRadius: '8px', color: '#664d03' }}>
        This job is not currently awaiting approval (status: <strong>{job.status}</strong>).
      </div>
    )
  }

  return (
    <div>
      <h1 style={{ fontSize: '22px', fontWeight: 700, marginBottom: '8px' }}>
        Review Draft
      </h1>
      <p style={{ color: '#6c757d', fontSize: '14px', marginBottom: '24px' }}>
        Review the generated draft below and approve or reject it.
      </p>

      {/* Draft preview */}
      <div
        style={{
          background: '#fff',
          border: '1px solid #dee2e6',
          borderRadius: '12px',
          padding: '32px',
          marginBottom: '24px',
          maxHeight: '60vh',
          overflowY: 'auto',
          fontSize: '15px',
          lineHeight: '1.7',
        }}
      >
        {draft ? (
          <ReactMarkdown>{draft}</ReactMarkdown>
        ) : (
          <p style={{ color: '#6c757d' }}>
            Draft preview unavailable. Download from the outputs page once approved.
          </p>
        )}
      </div>

      {/* Action panel */}
      {!action ? (
        <div style={{ display: 'flex', gap: '12px' }}>
          <button
            onClick={() => setAction('approve')}
            style={{
              background: '#198754',
              color: '#fff',
              border: 'none',
              borderRadius: '6px',
              padding: '12px 24px',
              fontWeight: 600,
              fontSize: '14px',
              cursor: 'pointer',
            }}
          >
            ✓ Approve
          </button>
          <button
            onClick={() => setAction('reject')}
            style={{
              background: '#dc3545',
              color: '#fff',
              border: 'none',
              borderRadius: '6px',
              padding: '12px 24px',
              fontWeight: 600,
              fontSize: '14px',
              cursor: 'pointer',
            }}
          >
            ✕ Reject
          </button>
        </div>
      ) : action === 'approve' ? (
        <div
          style={{
            background: '#d1e7dd',
            borderRadius: '8px',
            padding: '20px',
          }}
        >
          <h3 style={{ fontWeight: 600, marginBottom: '12px', color: '#0a3622' }}>
            Approve this draft
          </h3>
          <textarea
            placeholder="Optional comment (e.g. 'Ready to publish — well structured.')…"
            value={comment}
            onChange={(e) => setComment(e.target.value)}
            rows={3}
            style={{
              width: '100%',
              padding: '10px',
              border: '1px solid #a3cfbb',
              borderRadius: '6px',
              fontSize: '14px',
              marginBottom: '12px',
              resize: 'vertical',
            }}
          />
          <div style={{ display: 'flex', gap: '8px' }}>
            <button
              onClick={handleApprove}
              disabled={loading}
              style={{
                background: '#198754',
                color: '#fff',
                border: 'none',
                borderRadius: '6px',
                padding: '10px 20px',
                fontWeight: 600,
                cursor: loading ? 'not-allowed' : 'pointer',
                opacity: loading ? 0.7 : 1,
              }}
            >
              {loading ? 'Approving…' : 'Confirm Approval'}
            </button>
            <button
              onClick={() => setAction(null)}
              style={{ background: '#e9ecef', border: 'none', borderRadius: '6px', padding: '10px 16px', cursor: 'pointer' }}
            >
              Cancel
            </button>
          </div>
        </div>
      ) : (
        <div
          style={{
            background: '#f8d7da',
            borderRadius: '8px',
            padding: '20px',
          }}
        >
          <h3 style={{ fontWeight: 600, marginBottom: '12px', color: '#58151c' }}>
            Reject this draft
          </h3>
          <textarea
            placeholder="Please explain what needs changing (required)…"
            value={feedback}
            onChange={(e) => setFeedback(e.target.value)}
            rows={4}
            required
            style={{
              width: '100%',
              padding: '10px',
              border: '1px solid #f1aeb5',
              borderRadius: '6px',
              fontSize: '14px',
              marginBottom: '12px',
              resize: 'vertical',
            }}
          />
          {error && (
            <p style={{ color: '#dc3545', fontSize: '13px', marginBottom: '8px' }}>{error}</p>
          )}
          <div style={{ display: 'flex', gap: '8px' }}>
            <button
              onClick={handleReject}
              disabled={loading || feedback.length < 10}
              style={{
                background: '#dc3545',
                color: '#fff',
                border: 'none',
                borderRadius: '6px',
                padding: '10px 20px',
                fontWeight: 600,
                cursor: loading || feedback.length < 10 ? 'not-allowed' : 'pointer',
                opacity: loading || feedback.length < 10 ? 0.7 : 1,
              }}
            >
              {loading ? 'Rejecting…' : 'Confirm Rejection'}
            </button>
            <button
              onClick={() => setAction(null)}
              style={{ background: '#e9ecef', border: 'none', borderRadius: '6px', padding: '10px 16px', cursor: 'pointer' }}
            >
              Cancel
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
