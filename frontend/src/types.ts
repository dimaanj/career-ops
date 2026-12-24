export interface Contact {
  id: number
  vacancy_id: number
  name: string
  role: string
  email: string | null
  telegram: string | null
  linkedin_url: string | null
  source: string
  confidence: number
  verified: boolean
}

export interface Artifact {
  id: number
  vacancy_id: number
  contact_id: number | null
  type: string
  content: string
  version: number
  created_at: string
}

export interface EventItem {
  id: number
  vacancy_id: number | null
  type: string
  message: string
  payload: Record<string, unknown>
  created_at: string
}

export interface VacancySummary {
  id: number
  title: string
  company: string
  source: string
  url: string
  score: number
  status: string
  salary: string | null
  location: string | null
  channel: string | null
  created_at: string
  updated_at: string
}

export interface ApprovalSummary {
  id: number
  vacancy_id: number
  vacancy_title: string
  company: string
  channel: string
  status: string
  artifact_version: number
  risk_flags: string[]
  created_at: string
  decided_at: string | null
  score: number
}

export interface VacancyDetail extends VacancySummary {
  description: string
  contacts: Contact[]
  artifacts: Artifact[]
  approval: ApprovalSummary | null
  events: EventItem[]
}

export interface ApprovalDetail extends ApprovalSummary {
  contact: Contact | null
  artifacts: Artifact[]
  vacancy: VacancySummary
  comment: string | null
}

export interface RunItem {
  id: number
  status: string
  started_at: string
  finished_at: string | null
  summary: string
}

export interface SourceItem {
  id: number
  name: string
  status: string
  last_sync_at: string | null
  detail: string
}

export interface ChannelItem {
  id: number
  name: string
  status: string
  daily_limit: number
  used_today: number
}

export interface AlertItem {
  type: string
  channel: string | null
  message: string
}

export interface Summary {
  counts: Record<string, number>
  approvals_pending: number
  last_run: RunItem | null
  alerts: AlertItem[]
}

export interface Settings {
  profile_name: string
  email_daily_limit: number
  form_daily_limit: number
  telegram_daily_limit: number
  linkedin_daily_limit: number
  suppressions: string[]
}

export interface ItemsResponse<T> {
  items: T[]
}

export interface VacanciesResponse {
  items: VacancySummary[]
  total: number
  limit: number
  offset: number
}

export interface DecisionResponse {
  id: number
  status: string
  action_id: number | null
  channel: string
  artifact_version: number
  message: string | null
}
