import type { JobStatus } from '../types/job'

const STATUS_CONFIG: Record<JobStatus, { label: string; bg: string; color: string }> = {
  pending:           { label: 'Pending',            bg: '#e9ecef', color: '#495057' },
  running:           { label: 'Running',            bg: '#cfe2ff', color: '#0a58ca' },
  awaiting_approval: { label: 'Awaiting Approval',  bg: '#fff3cd', color: '#664d03' },
  approved:          { label: 'Approved',            bg: '#d1e7dd', color: '#0a3622' },
  rejected:          { label: 'Rejected',            bg: '#f8d7da', color: '#58151c' },
  completed:         { label: 'Completed',           bg: '#d1e7dd', color: '#0a3622' },
  failed:            { label: 'Failed',              bg: '#f8d7da', color: '#58151c' },
}

export default function StatusBadge({ status }: { status: JobStatus }) {
  const cfg = STATUS_CONFIG[status] ?? { label: status, bg: '#e9ecef', color: '#495057' }
  return (
    <span
      style={{
        display: 'inline-block',
        padding: '3px 10px',
        borderRadius: '12px',
        fontSize: '12px',
        fontWeight: 600,
        background: cfg.bg,
        color: cfg.color,
        letterSpacing: '0.3px',
      }}
    >
      {cfg.label}
    </span>
  )
}
