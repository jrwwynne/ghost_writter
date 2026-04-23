import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { jobsApi } from '../api/jobs'

const TONES = ['technical', 'conversational', 'executive', 'tutorial']

const card: React.CSSProperties = {
  background: '#fff',
  borderRadius: '12px',
  border: '1px solid #dee2e6',
  padding: '32px',
  maxWidth: '640px',
}

const fieldGroup: React.CSSProperties = {
  marginBottom: '20px',
}

const label: React.CSSProperties = {
  display: 'block',
  fontWeight: 600,
  fontSize: '14px',
  marginBottom: '6px',
  color: '#212529',
}

const input: React.CSSProperties = {
  width: '100%',
  padding: '10px 12px',
  border: '1px solid #ced4da',
  borderRadius: '6px',
  fontSize: '14px',
  outline: 'none',
  transition: 'border-color 0.15s',
}

const hint: React.CSSProperties = {
  fontSize: '12px',
  color: '#6c757d',
  marginTop: '4px',
}

const btn: React.CSSProperties = {
  background: '#ff9900',
  color: '#fff',
  border: 'none',
  borderRadius: '6px',
  padding: '12px 28px',
  fontSize: '15px',
  fontWeight: 600,
  cursor: 'pointer',
  transition: 'opacity 0.15s',
}

export default function CreateJob() {
  const navigate = useNavigate()
  const [topic, setTopic] = useState('')
  const [audience, setAudience] = useState('AWS solutions architects')
  const [tone, setTone] = useState('technical')
  const [wordCount, setWordCount] = useState(1500)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function handleSubmit(e: FormEvent) {
    e.preventDefault()
    setError(null)
    setLoading(true)
    try {
      const response = await jobsApi.create({
        topic,
        audience,
        tone,
        targetWordCount: wordCount,
      })
      navigate(`/jobs/${response.job_id}`)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An unexpected error occurred.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div>
      <h1 style={{ fontSize: '24px', fontWeight: 700, marginBottom: '8px' }}>
        New Blog Job
      </h1>
      <p style={{ color: '#6c757d', marginBottom: '28px', fontSize: '14px' }}>
        Submit a topic and the pipeline will research, draft, validate, and prepare it for your review.
      </p>

      <form onSubmit={handleSubmit} style={card}>
        <div style={fieldGroup}>
          <label style={label} htmlFor="topic">Topic *</label>
          <input
            id="topic"
            style={input}
            type="text"
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            placeholder="e.g. Building cost-optimised serverless pipelines with AWS Lambda"
            required
            minLength={10}
            maxLength={500}
          />
          <p style={hint}>Be specific — a focused topic produces a better outline.</p>
        </div>

        <div style={fieldGroup}>
          <label style={label} htmlFor="audience">Target Audience *</label>
          <input
            id="audience"
            style={input}
            type="text"
            value={audience}
            onChange={(e) => setAudience(e.target.value)}
            placeholder="e.g. AWS solutions architects, serverless developers"
            required
          />
        </div>

        <div style={fieldGroup}>
          <label style={label} htmlFor="tone">Tone</label>
          <select
            id="tone"
            style={{ ...input, background: '#fff' }}
            value={tone}
            onChange={(e) => setTone(e.target.value)}
          >
            {TONES.map((t) => (
              <option key={t} value={t}>
                {t.charAt(0).toUpperCase() + t.slice(1)}
              </option>
            ))}
          </select>
        </div>

        <div style={fieldGroup}>
          <label style={label} htmlFor="wordCount">Target Word Count</label>
          <input
            id="wordCount"
            style={input}
            type="number"
            value={wordCount}
            onChange={(e) => setWordCount(Number(e.target.value))}
            min={500}
            max={10000}
            step={100}
          />
          <p style={hint}>Recommended: 1,000–2,500 words for a technical blog post.</p>
        </div>

        {error && (
          <div
            style={{
              background: '#f8d7da',
              color: '#58151c',
              padding: '12px 16px',
              borderRadius: '6px',
              marginBottom: '16px',
              fontSize: '14px',
            }}
          >
            {error}
          </div>
        )}

        <button type="submit" style={{ ...btn, opacity: loading ? 0.7 : 1 }} disabled={loading}>
          {loading ? 'Submitting…' : 'Generate Blog Post'}
        </button>
      </form>
    </div>
  )
}
