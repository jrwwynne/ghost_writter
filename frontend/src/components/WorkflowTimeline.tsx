import type { Job, JobStage } from '../types/job'
import { WORKFLOW_STAGES } from '../types/job'

function stageStatus(
  stage: JobStage,
  job: Job,
): 'completed' | 'in_progress' | 'failed' | 'pending' {
  const record = job.stage_history.find((r) => r.stage === stage)
  if (!record) return 'pending'
  return record.status as 'completed' | 'in_progress' | 'failed'
}

const ICON: Record<string, string> = {
  completed: '✓',
  in_progress: '◎',
  failed: '✕',
  pending: '○',
}

const COLOUR: Record<string, string> = {
  completed: '#198754',
  in_progress: '#0d6efd',
  failed: '#dc3545',
  pending: '#adb5bd',
}

export default function WorkflowTimeline({ job }: { job: Job }) {
  return (
    <div style={{ marginTop: '24px' }}>
      <h3 style={{ fontSize: '15px', fontWeight: 600, marginBottom: '16px', color: '#495057' }}>
        Workflow Progress
      </h3>
      <ol style={{ listStyle: 'none', position: 'relative' }}>
        {WORKFLOW_STAGES.map(({ stage, label }, idx) => {
          const status = stageStatus(stage, job)
          const color = COLOUR[status]
          const record = job.stage_history.find((r) => r.stage === stage)

          return (
            <li
              key={stage}
              style={{
                display: 'flex',
                alignItems: 'flex-start',
                gap: '12px',
                paddingBottom: idx < WORKFLOW_STAGES.length - 1 ? '16px' : 0,
                position: 'relative',
              }}
            >
              {/* Vertical connector line */}
              {idx < WORKFLOW_STAGES.length - 1 && (
                <div
                  style={{
                    position: 'absolute',
                    left: '9px',
                    top: '20px',
                    width: '2px',
                    height: '100%',
                    background: status === 'completed' ? '#198754' : '#dee2e6',
                  }}
                />
              )}

              {/* Status icon */}
              <span
                style={{
                  display: 'inline-flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  width: '20px',
                  height: '20px',
                  borderRadius: '50%',
                  background: color,
                  color: '#fff',
                  fontSize: '11px',
                  fontWeight: 700,
                  flexShrink: 0,
                  zIndex: 1,
                }}
              >
                {ICON[status]}
              </span>

              {/* Stage info */}
              <div style={{ flex: 1 }}>
                <span
                  style={{
                    fontSize: '14px',
                    fontWeight: status === 'in_progress' ? 600 : 400,
                    color: status === 'pending' ? '#adb5bd' : '#1a1a2e',
                  }}
                >
                  {label}
                </span>
                {record?.completed_at && (
                  <div style={{ fontSize: '12px', color: '#6c757d', marginTop: '2px' }}>
                    Completed {new Date(record.completed_at).toLocaleTimeString('en-GB')}
                  </div>
                )}
                {record?.error && (
                  <div style={{ fontSize: '12px', color: '#dc3545', marginTop: '2px' }}>
                    {record.error}
                  </div>
                )}
              </div>
            </li>
          )
        })}
      </ol>
    </div>
  )
}
