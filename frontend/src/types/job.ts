// Shared TypeScript types — kept in sync with backend Pydantic models

export type JobStatus =
  | 'pending'
  | 'running'
  | 'awaiting_approval'
  | 'approved'
  | 'rejected'
  | 'completed'
  | 'failed'

export type JobStage =
  | 'CreateJobContext'
  | 'GenerateOutline'
  | 'ResearchSources'
  | 'ValidateClaims'
  | 'DraftArticle'
  | 'EditArticle'
  | 'GenerateMetadata'
  | 'AwaitHumanApproval'
  | 'FinaliseOutputs'
  | 'CompleteJob'
  | 'Failed'

export type ApprovalState = 'not_required' | 'pending' | 'approved' | 'rejected'

export interface StageRecord {
  stage: JobStage
  status: 'in_progress' | 'completed' | 'failed'
  started_at: string
  completed_at: string | null
  error: string | null
}

export interface ArtifactLocations {
  input_json: string | null
  outline_json: string | null
  research_pack_json: string | null
  validation_report_json: string | null
  draft_v1_md: string | null
  edited_draft_md: string | null
  final_blog_md: string | null
  seo_metadata_json: string | null
  linkedin_post_md: string | null
}

export interface Job {
  job_id: string
  status: JobStatus
  current_stage: JobStage | null
  topic: string
  audience: string
  tone: string
  target_word_count: number
  approval_state: ApprovalState
  reviewer_feedback: string | null
  artifacts: ArtifactLocations
  stage_history: StageRecord[]
  error_message: string | null
  created_at: string
  updated_at: string
}

export interface CreateJobRequest {
  topic: string
  audience: string
  tone: string
  targetWordCount: number
}

export interface CreateJobResponse {
  job_id: string
  status: JobStatus
  message: string
}

export interface JobOutputs {
  job_id: string
  status: JobStatus
  final_blog_url: string | null
  seo_metadata_url: string | null
  linkedin_post_url: string | null
  outline_url: string | null
  research_pack_url: string | null
  validation_report_url: string | null
  draft_v1_url: string | null
  edited_draft_url: string | null
}

// Workflow stages in display order
export const WORKFLOW_STAGES: { stage: JobStage; label: string }[] = [
  { stage: 'CreateJobContext', label: 'Initialise' },
  { stage: 'GenerateOutline', label: 'Generate Outline' },
  { stage: 'ResearchSources', label: 'Research Sources' },
  { stage: 'ValidateClaims', label: 'Validate Claims' },
  { stage: 'DraftArticle', label: 'Draft Article' },
  { stage: 'EditArticle', label: 'Edit Article' },
  { stage: 'GenerateMetadata', label: 'Generate Metadata' },
  { stage: 'AwaitHumanApproval', label: 'Awaiting Approval' },
  { stage: 'FinaliseOutputs', label: 'Finalise Outputs' },
  { stage: 'CompleteJob', label: 'Complete' },
]
