import { getInitData } from './telegram'
import type {
  ApprovalDetail,
  ApprovalSummary,
  Artifact,
  ChannelItem,
  DecisionResponse,
  ItemsResponse,
  RunItem,
  Settings,
  SourceItem,
  Summary,
  VacanciesResponse,
  VacancyDetail,
  VacancySummary,
} from './types'

const API_BASE = '/api/v1'

export class ApiError extends Error {
  status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

export async function apiFetch<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers)
  headers.set('Accept', 'application/json')
  if (options.body) headers.set('Content-Type', 'application/json')
  const initData = getInitData()
  if (initData) headers.set('X-Telegram-Init-Data', initData)

  let response: Response
  try {
    response = await fetch(`${API_BASE}${path}`, { ...options, headers })
  } catch {
    throw new ApiError(0, 'Нет соединения с сервером')
  }
  if (!response.ok) {
    let detail = response.statusText || `Ошибка ${response.status}`
    try {
      const data = (await response.json()) as { detail?: unknown }
      if (typeof data.detail === 'string') detail = data.detail
    } catch {
      // ignore non-JSON error body
    }
    throw new ApiError(response.status, detail)
  }
  return response.json() as Promise<T>
}

export interface VacancyQuery {
  status?: string
  source?: string
  q?: string
  limit?: number
  offset?: number
}

export const api = {
  summary: () => apiFetch<Summary>('/summary'),

  vacancies: (query: VacancyQuery = {}) => {
    const params = new URLSearchParams()
    if (query.status) params.set('status', query.status)
    if (query.source) params.set('source', query.source)
    if (query.q) params.set('q', query.q)
    if (query.limit !== undefined) params.set('limit', String(query.limit))
    if (query.offset !== undefined) params.set('offset', String(query.offset))
    const suffix = params.toString() ? `?${params.toString()}` : ''
    return apiFetch<VacanciesResponse>(`/vacancies${suffix}`)
  },

  vacancy: (id: number) => apiFetch<VacancyDetail>(`/vacancies/${id}`),

  approvals: (status = 'pending') =>
    apiFetch<ItemsResponse<ApprovalSummary>>(`/approvals?status=${encodeURIComponent(status)}`),

  approval: (id: number) => apiFetch<ApprovalDetail>(`/approvals/${id}`),

  decide: (
    approvalId: number,
    body: {
      decision: 'approve' | 'skip' | 'regenerate' | 'edit'
      artifact_version: number
      comment?: string
      idempotency_key: string
      artifact_id?: number
      content?: string
    },
  ) =>
    apiFetch<DecisionResponse>(`/approvals/${approvalId}/decision`, {
      method: 'POST',
      body: JSON.stringify(body),
    }),

  editArtifact: (approvalId: number, artifactId: number, content: string, artifactVersion: number) =>
    apiFetch<Artifact>(`/approvals/${approvalId}/artifacts/${artifactId}/edit`, {
      method: 'POST',
      body: JSON.stringify({ content, artifact_version: artifactVersion }),
    }),

  runs: () => apiFetch<ItemsResponse<RunItem>>('/runs'),
  sources: () => apiFetch<ItemsResponse<SourceItem>>('/sources'),
  channels: () => apiFetch<ItemsResponse<ChannelItem>>('/channels'),
  settings: () => apiFetch<Settings>('/settings'),
}

export type { VacancySummary }
