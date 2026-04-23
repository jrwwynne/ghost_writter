import { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { jobsApi } from '../api/jobs'
import type { JobOutputs } from '../types/job'
import OutputArtifacts from '../components/OutputArtifacts'

export default function Outputs() {
  const { jobId } = useParams<{ jobId: string }>()
  const [outputs, setOutputs] = useState<JobOutputs | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!jobId) return
    jobsApi
      .getOutputs(jobId)
      .then(setOutputs)
      .catch((err) => setError(err instanceof Error ? err.message : 'Failed to load outputs.'))
  }, [jobId])

  if (error) {
    return (
      <div style={{ background: '#f8d7da', color: '#58151c', padding: '16px', borderRadius: '8px' }}>
        {error}
      </div>
    )
  }

  if (!outputs) return <p style={{ color: '#6c757d' }}>Loading outputs…</p>

  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', gap: '16px', marginBottom: '24px' }}>
        <h1 style={{ fontSize: '22px', fontWeight: 700, flex: 1 }}>
          Job Outputs
        </h1>
        <Link
          to={`/jobs/${jobId}`}
          style={{ fontSize: '14px', color: '#0d6efd', textDecoration: 'none' }}
        >
          ← Back to job
        </Link>
      </div>

      {outputs.status !== 'completed' && (
        <div
          style={{
            background: '#fff3cd',
            color: '#664d03',
            padding: '14px 18px',
            borderRadius: '8px',
            marginBottom: '20px',
            fontSize: '14px',
          }}
        >
          Job is not yet complete (status: <strong>{outputs.status}</strong>).
          Some artefacts may be missing.
        </div>
      )}

      <div
        style={{
          background: '#fff',
          border: '1px solid #dee2e6',
          borderRadius: '12px',
          padding: '28px',
        }}
      >
        <OutputArtifacts outputs={outputs} />
      </div>

      <p style={{ fontSize: '12px', color: '#6c757d', marginTop: '16px' }}>
        Download links expire after 1 hour. Refresh this page to generate new links.
      </p>
    </div>
  )
}
