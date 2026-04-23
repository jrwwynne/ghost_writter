import { useEffect, useState, useCallback } from 'react'
import { useParams, Link } from 'react-router-dom'
import { jobsApi } from '../api/jobs'
import type { Job } from '../types/job'
import WorkflowTimeline from '../components/WorkflowTimeline'
import StatusBadge from '../components/StatusBadge'

const POLL_INTERVAL_MS = 5000

const card: React.CSSProperties = {
  background: '#fff',
  borderRadius: '12px',
  border: '1px solid #dee2e6',
  padding: '28px',
  marginBottom: '20px',
}

export default function JobDetail() {
  const { jobId } = useParams<{ jobId: string }>()
  const [job, setJob] = useState<Job | null>(null)
  const [error, setError] = useState<string | null>(null)

  const fetchJob = useCallback(async () => {
    if (!jobId) return
    try {
      const data = await jobsApi.get(jobId)
      setJob(data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load job.')
    }
  }, [jobId])

  useEffect(() => {
    fetchJob()
    // Poll while the job is still processing
    const timer = setInterval(() => {
      if (job && ['completed', 'failed', 'rejected'].includes(job.status)) return
      fetchJob()
    }, POLL_INTERVAL_MS)
    return () => clearInterval(timer)
  }, [fetchJob, job?.status])

  if (error) {
    return (
      <div style={{ color: '#dc3545', padding: '20px', background: '#f8d7da', borderRadius: '8px' }}>
        {error}
      </div>
    )
  }

  if (!job) {
    return <p style={{ color: '#6c757d' }}>Loading job…</p>
  }

  const isTerminal = ['completed', 'failed', 'rejected'].includes(job.status)

  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '24px' }}>
        <h1 style={{ fontSize: '22px', fontWeight: 700, flex: 1 }}>
          {job.topic.length > 70 ? job.topic.slice(0, 70) + '…' : job.topic}
        </h1>
        <StatusBadge status={job.status} />
      </div>

      {/* Job metadata */}
      <div style={card}>
        <table style={{ width: '100%', fontSize: '14px', borderCollapse: 'collapse' }}>
          <tbody>
            {[
              ['Job ID', job.job_id],
              ['Audience', job.audience],
              ['Tone', job.tone],
              ['Target Words', job.target_word_count.toLocaleString()],
              ['Created', new Date(job.created_at).toLocaleString('en-GB')],
              ['Last Updated', new Date(job.updated_at).toLocaleString('en-GB')],
            ].map(([k, v]) => (
              <tr key={k} style={{ borderBottom: '1px solid #f1f3f4' }}>
                <td style={{ padding: '8px 0', color: '#6c757d', width: '140px', fontWeight: 500 }}>{k}</td>
                <td style={{ padding: '8px 0', fontFamily: k === 'Job ID' ? 'monospace' : undefined }}>{v}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Workflow timeline */}
      <div style={card}>
        <WorkflowTimeline job={job} />
      </div>

      {/* Error display */}
      {job.error_message && (
        <div
          style={{
            background: '#f8d7da',
            color: '#58151c',
            padding: '16px',
            borderRadius: '8px',
            marginBottom: '16px',
            fontSize: '14px',
          }}
        >
          <strong>Error:</strong> {job.error_message}
        </div>
      )}

      {/* Action buttons */}
      <div style={{ display: 'flex', gap: '12px', flexWrap: 'wrap' }}>
        {job.status === 'awaiting_approval' && (
          <Link
            to={`/jobs/${job.job_id}/review`}
            style={{
              background: '#ff9900',
              color: '#fff',
              padding: '10px 20px',
              borderRadius: '6px',
              textDecoration: 'none',
              fontWeight: 600,
              fontSize: '14px',
            }}
          >
            Review &amp; Approve
          </Link>
        )}
        {job.status === 'completed' && (
          <Link
            to={`/jobs/${job.job_id}/outputs`}
            style={{
              background: '#198754',
              color: '#fff',
              padding: '10px 20px',
              borderRadius: '6px',
              textDecoration: 'none',
              fontWeight: 600,
              fontSize: '14px',
            }}
          >
            View Outputs
          </Link>
        )}
        {!isTerminal && (
          <p style={{ fontSize: '13px', color: '#6c757d', alignSelf: 'center' }}>
            Refreshing every {POLL_INTERVAL_MS / 1000}s…
          </p>
        )}
      </div>
    </div>
  )
}
