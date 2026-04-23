import { api } from './client'
import type {
  CreateJobRequest,
  CreateJobResponse,
  Job,
  JobOutputs,
} from '../types/job'

export const jobsApi = {
  create: (body: CreateJobRequest) =>
    api.post<CreateJobResponse>('/jobs', body),

  get: (jobId: string) =>
    api.get<Job>(`/jobs/${jobId}`),

  getOutputs: (jobId: string) =>
    api.get<JobOutputs>(`/jobs/${jobId}/outputs`),

  approve: (jobId: string, comment?: string) =>
    api.post<Job>(`/jobs/${jobId}/approve`, { comment: comment ?? null }),

  reject: (jobId: string, feedback: string) =>
    api.post<Job>(`/jobs/${jobId}/reject`, { feedback }),
}
