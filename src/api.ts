export type Fields = Record<string, string[]>

export type EducationEntry = {
  institution: string
  degree: string
  dates: string
  location: string
  score: string
  coursework: string[]
  details: string[]
}

export type ProfileDetails = {
  education: EducationEntry[]
  certifications: { title: string; issuer: string; date: string }[]
  coursework: string[]
  skills: Record<string, string[]>
  skill_evidence: { listed: string[]; project: string[]; demonstrated: string[] }
  normalized_skills: string[]
  projects: { title: string; technologies: string[] }[]
  summary: { present: boolean; lines: string[]; header?: string[]; empty_message: string }
  experience: { present: boolean; lines: string[]; empty_message: string }
}

export type Profile = {
  column_pages?: number[]
  raw: string
  normalized_raw?: string
  details?: ProfileDetails
  sections: Fields
}

export type Workspace = {
  email: string
  profile: Partial<Profile>
  items: { id: string; title: string }[]
  role: string
  sample: string
}

export type Role = {
  id: string
  name: string
  summary: string
  required: string[]
  preferred: string[]
  keywords: string[]
  interviewTopics: string[]
  projectIdeas: { title: string; skills: string[]; brief: string }[]
}

export type EvidenceRow = {
  skill: string
  points: number
  excerpt: string
  source: string
  why: string
  decision: { kind?: string; detail?: string }
}

export type Report = {
  required: EvidenceRow[]
  preferred: EvidenceRow[]
  required_score: number | null
  preferred_score: number | null
}

export type Proposal = { key: string; label: string; before: string; after: string }

export type Analysis = {
  profile_changed?: boolean
  id: string
  title: string
  kind: string
  revision: number
  target: Fields
  sections: Fields
  original: string
  notice: string
  approved: string[]
  report: Report
  tailored: Fields
  reference?: { name: string; fit: number | null; ats: number | null; notes: string }
  proposals: Proposal[]
}

export type InsightRow = {
  keyword: boolean
  evidence_state: string
  coaching?: { title: string; detail: string } | null
  primary_state: string
  project?: string
  identity: { id: string; status: string; version: number }
  skill: string
  category: string
  exact: number
  related: number
  related_via: string | null
  credit: number
  present: boolean
  listed: boolean
  strength: 'strong' | 'demonstrated' | 'claimed' | 'related' | 'missing'
  level: number
  level_label: string
  verification: 'source text' | 'student confirmed' | 'none'
  excerpt: string
  source: string
  why: string
  decision: { kind?: string; detail?: string }
}

export type ATSCheck = {
  key: string
  label: string
  pass: boolean
  detail: string
  weight: number
  group?: 'format' | 'keyword'
  fix?: string
  deducted_points?: number
  value?: number
}
export type ATSGroup = { score: number; checks: ATSCheck[] }
export type ATS = {
  target_estimate: number | null
  score: number
  format_score: number
  keyword_score: number | null
  checks: ATSCheck[]
  format?: ATSGroup
  keyword?: ATSGroup | null
}

export type MandatoryStates = Record<'demonstrated' | 'associated' | 'academic_or_listed' | 'verify' | 'missing', string[]>

export type Insights = {
  verified_answers?: Record<string, number>
  eligibility: { condition: string; status: string; reason: string }[]
  mandatory_status: MandatoryStates
  project_evidence: { title: string; evidence: { skill: string; excerpt: string; kind: string }[] }[]
  readiness: number | null
  review_clauses: string[]
  readiness_insufficient: boolean
  readiness_components: { label: string; score: number; weight: number; original_weight: number }[]
  unknown_requirements: string[]
  alternative_groups: string[]
  role_fit: number
  required_score: number | null
  preferred_score: number | null
  required_evidence: number | null
  preferred_evidence: number | null
  exact_required_score: number | null
  evidence_score: number
  project_score: number
  ats: ATS
  rows: InsightRow[]
  required: string[]
  preferred: string[]
  strengths: InsightRow[]
  gaps: InsightRow[]
  next_actions: string[]
}

export type RoleFit = {
  mandatory_status: MandatoryStates
  coding_answers?: Record<string, number>
  readiness: number
  explanation: string
  breakdown: { label: string; score: number; weight: number }[]
  evidence: { skill: string; matched_option: string; evidence_state: string; excerpt: string; source: string; project?: string }[]
  projects: { title: string; relevance_points: number; demonstrated: string[] }[]
  missing_preferred: string[]
  actions: string[]
  missing_required: string[]
  verified_answers?: Record<string, number>
  id: string
  name: string
  summary: string
  fit: number
  band: string
  required_score: number | null
  preferred_score: number | null
  ats_score: number
  format_score: number
  keyword_score: number | null
  found: string[]
  strengths: string[]
  gaps: string[]
  weak: string[]
}
export type RoleFitList = { recommendations?: RoleFit[]; best: RoleFit | null; roles: RoleFit[]; paths: { kind: string; role: string; name: string; demonstrated: string[]; missing: string[] }[] }

export type ReviewPoint = { title: string; detail: string; evidence?: string }
export type ReviewMinus = { title: string; detail: string; severity: 'high' | 'medium' | 'low' }
export type ReviewChange = {
  where: string
  current: string
  suggested: string
  reason: string
  section?: string
  draft?: string
}
export type RewrittenResume = {
  header: string[]
  coursework: string[]
  certifications: string[]
  title: string
  summary: string[]
  skills: string[]
  projects: string[]
  experience: string[]
  education: string[]
  achievements: string[]
  other?: string[]
  to_learn: string[]
}
export type Review = {
  provider: 'rules' | 'llm'
  role: string
  generated: number
  revision?: number
  plus: ReviewPoint[]
  minus: ReviewMinus[]
  changes: ReviewChange[]
  rewritten: RewrittenResume
  notes: string[]
}

export type Resource = { title: string; platform: string; url: string; type: string; hours: number }

export type RoadmapStep = {
  id: string
  skill: string
  category: string
  priority: 'required' | 'preferred'
  reason: string
  estimated_hours: number
  week: number
  resources: Resource[]
  project: { title: string; brief: string; target_skills?: string[]; stack?: string[]; role?: string; scope?: string; milestones?: string[]; delivery?: string; checkpoint?: string; interview?: string }
  checkpoint: string
  status: 'todo' | 'doing' | 'done'
}

export type Plan = {
  id: string
  analysis: string
  revision: number
  created: number
  progress: { done: number; total: number; percent: number }
  role: string
  role_name: string
  hours_per_week: number
  target_date: string | null
  total_hours: number
  weeks: number
  available_weeks: number | null
  on_track: boolean
  steps: RoadmapStep[]
  summary: string
  advice: string[]
}

export type Question = {
  id: string
  section: string
  topic: string
  difficulty: string
  question: string
  options: string[]
  code?: string
}

export type Attempt = {
  id: string
  role: string
  sections: string[]
  questions: Question[]
  total: number
  started: number
  deadline: number
  duration_min?: number
  server_time: number
  remaining?: number
  status: string
}

export type AttemptSummary = {
  id: string
  role: string
  sections: string[]
  score: number | null
  total: number
  status: string
  started: number
  submitted: number | null
  percent: number
}

export type TopicStats = { correct: number; total: number; percent: number }

export type AttemptResult = {
  id: string
  role: string
  sections: string[]
  score: number
  total: number
  percent: number
  correct: number
  wrong: number
  unanswered: number
  per_section: Record<string, TopicStats>
  per_topic: Record<string, TopicStats>
  review: (Question & { chosen: number | null; correct: number; is_correct: boolean; explanation: string })[]
  late: boolean
  started: number
  submitted: number
  duration_used: number
  status: string
}

export type JobMatch = {
  fit: number
  matched: string[]
  partial: string[]
  missing: string[]
  rows: InsightRow[]
  reasons: string[]
}

export type Job = {
  id: string
  company: string
  role: string
  role_id: string
  location: string
  mode: string
  experience: string
  salary: string
  posted: string
  skills: string[]
  description: string
  apply_url: string
  source: string
  saved: boolean
  live?: boolean
  match: JobMatch
}

export type JobFilters = {
  roles: [string, string][]
  locations: string[]
  modes: string[]
  experience: string[]
}

export type LiveStatus = { enabled: boolean; provider: string | null; ttl_hours: number }
export type JobsResponse = {
  total: number
  live_count: number
  jobs: Job[]
  filters: JobFilters
  live: LiveStatus
}

export type Application = {
  id: string
  student?: string
  job: string
  company: string
  role: string
  location: string | null
  status: string
  applied: number | null
  updated: number
  notes: string
  apply_url: string | null
  skills: string[]
}

export type Tracker = { items: Application[]; counts: Record<string, number>; statuses: string[] }

export type InterviewSession = {
  id: string
  student?: string
  role: string
  scheduled: string | null
  interviewer: string
  status: 'planned' | 'completed' | 'cancelled'
  rating: number | null
  notes: string
  created: number
}

export type Interview = {
  role: string
  role_name: string
  platform: string
  platform_note: string
  checklist: string[]
  prep_questions: string[]
  topics: string[]
  gaps: string[]
  sessions: InterviewSession[]
}

export type Dashboard = {
  readiness: { score: number; band: string; parts: { label: string; score: number; weight: number }[] }
  profile: { percent: number; checks: { label: string; pass: boolean }[] }
  recommended_role: { id: string; name: string; fit: number } | null
  analyses: {
    id: string
    title: string
    role_fit: number
    required_score: number | null
    preferred_score: number | null
    ats_score: number | null
    gaps: string[]
    next_actions: string[]
  }[]
  practice: {
    best: number
    attempts: number
    recent: { percent: number; started: number }[]
  }
  roadmap: { analysis: string | null; progress: { done: number; total: number; percent: number }; summary: string | null; role_name: string | null }
  applications: { counts: Record<string, number>; total: number }
  interview: { planned: number; completed: number; cancelled: number }
  jobs: Job[]
  next_actions: string[]
}

export type AIStatus = { enabled: boolean; provider: string; model: string }
export type AIPolish = { provider: string; suggestions: { before: string; after: string; note: string; changed: boolean }[] }

const pendingReads = new Map<string, Promise<unknown>>()

export function api<T>(path: string, method = 'GET', body?: unknown): Promise<T> {
  if (method !== 'GET') {
    pendingReads.clear()
    return request<T>(path, method, body)
  }
  const existing = pendingReads.get(path)
  if (existing) return existing as Promise<T>
  const pending = request<T>(path, method, body).finally(() => {
    if (pendingReads.get(path) === pending) pendingReads.delete(path)
  })
  pendingReads.set(path, pending)
  return pending
}

async function request<T>(path: string, method: string, body?: unknown): Promise<T> {
  const multipart = body instanceof FormData
  const response = await fetch('/api/' + path, {
    method,
    headers: body && !multipart ? { 'Content-Type': 'application/json' } : {},
    body: multipart ? body : body ? JSON.stringify(body) : undefined,
  })
  if (!response.ok) {
    const payload = await response.json().catch(() => ({}))
    throw new Error(typeof payload.detail === 'string' ? payload.detail : 'Something went wrong. Try again.')
  }
  const data = await response.json()
  if ((path === 'profile/role-fit' && !data?.best?.mandatory_status) ||
      (/^analyses\/[^/]+\/insights(?:\?|$)/.test(path) && !Array.isArray(data?.eligibility))) {
    throw new Error('The running PlacementPilot server is older than this page. Restart Start Placement Pilot.cmd and refresh.')
  }
  return data as T
}

export function when(seconds: number | null): string {
  if (!seconds) return '—'
  return new Date(seconds * 1000).toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' })
}

export function clock(seconds: number): string {
  const safe = Math.max(0, Math.floor(seconds))
  return `${String(Math.floor(safe / 60)).padStart(2, '0')}:${String(safe % 60).padStart(2, '0')}`
}

export function scoreTone(score: number): string {
  if (score >= 75) return 'good'
  if (score >= 50) return 'mid'
  return 'low'
}

export const STATUS_LABELS: Record<string, string> = {
  saved: 'Saved',
  applied: 'Applied',
  oa: 'Online assessment',
  interview: 'Interview',
  offer: 'Offer',
  rejected: 'Rejected',
}
