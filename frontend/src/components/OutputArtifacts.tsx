import type { JobOutputs } from '../types/job'

interface Artefact {
  label: string
  url: string | null | undefined
  icon: string
}

export default function OutputArtifacts({ outputs }: { outputs: JobOutputs }) {
  const artefacts: Artefact[] = [
    { label: 'Final Blog Post', url: outputs.final_blog_url, icon: '📄' },
    { label: 'SEO Metadata', url: outputs.seo_metadata_url, icon: '🔍' },
    { label: 'LinkedIn Post', url: outputs.linkedin_post_url, icon: '💼' },
    { label: 'Outline', url: outputs.outline_url, icon: '📋' },
    { label: 'Research Pack', url: outputs.research_pack_url, icon: '🔬' },
    { label: 'Validation Report', url: outputs.validation_report_url, icon: '✅' },
    { label: 'Draft v1', url: outputs.draft_v1_url, icon: '📝' },
    { label: 'Edited Draft', url: outputs.edited_draft_url, icon: '✏️' },
  ]

  const available = artefacts.filter((a) => a.url)
  const pending = artefacts.filter((a) => !a.url)

  return (
    <div>
      {available.length > 0 && (
        <div>
          <h3 style={{ fontSize: '15px', fontWeight: 600, marginBottom: '12px', color: '#495057' }}>
            Download Artefacts
          </h3>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(200px, 1fr))', gap: '12px' }}>
            {available.map(({ label, url, icon }) => (
              <a
                key={label}
                href={url!}
                target="_blank"
                rel="noreferrer"
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '10px',
                  padding: '12px 16px',
                  background: '#fff',
                  border: '1px solid #dee2e6',
                  borderRadius: '8px',
                  textDecoration: 'none',
                  color: '#0d6efd',
                  fontSize: '14px',
                  fontWeight: 500,
                  transition: 'border-color 0.15s',
                }}
              >
                <span style={{ fontSize: '20px' }}>{icon}</span>
                {label}
              </a>
            ))}
          </div>
        </div>
      )}

      {pending.length > 0 && (
        <div style={{ marginTop: '16px' }}>
          <p style={{ fontSize: '13px', color: '#6c757d' }}>
            Not yet available: {pending.map((a) => a.label).join(', ')}
          </p>
        </div>
      )}
    </div>
  )
}
