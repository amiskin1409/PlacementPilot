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

export type Proposal = {
  key: string
  label: string
  before: string
  after: string
  reason?: string
  evidence?: string
  kind?: string
  section?: string
}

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
  project_blocks: {title:string; lines:string[]}[]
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
export type TailoringMove = {
  title: string
  from: number
  to: number
  score: number
  skills: string[]
  evidence: string[]
  reason: string
}
export type Tailoring = {
  projects: {
    original: string[]
    proposed: string[]
    moves: TailoringMove[]
    changed: boolean
    scores: Record<string, number>
  }
  skills: {
    original: string[]
    lines: string[]
    removed: string[]
    normalised: { before: string; after: string }[]
  }
  duplicates: Record<string, string[]>
  excluded: { skill: string; reason: string }[]
  ats: {
    before: { score: number | null; format_score: number | null; keyword_score: number | null }
    after: { score: number | null; format_score: number | null; keyword_score: number | null }
    changed: boolean
    explanation: string
  }
  readiness: {
    before: number | null
    after: number | null
    unchanged: boolean
    explanation: string
  }
  preserved: Record<string, string[]>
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
  tailoring: Tailoring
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
  state?:string; dependencies?:string[]; difficulty?:string; spent?:number; topics?:string[]; verified_answers?:Record<string,number>
  status: 'todo' | 'doing' | 'done' | 'skipped'
}

export type Plan = {
  format?:number; analysis_revision?:number; strategy?:string; start?:string; actual?:number; projected?:number;
  deferred?:string[]; timeline?:{date:string;skill:string;activity:string;hours:number}[];
  preferences?:{days:number;hours:number;period:string;include_optional:boolean;[key:string]:unknown};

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
  category?: string
  skill?: string
  type?: string
  estimated_time?: number
  difficulty: string
  question: string
  options: string[]
  code?: string
}

export type Attempt = {
  saved_answers?: Record<string,number>
  id: string
  role: string
  kind?: string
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
  kind?: string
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
  kind?: string
  sections: string[]
  score: number
  total: number
  percent: number
  correct: number
  wrong: number
  unanswered: number
  negative_marking?: boolean
  per_section: Record<string, TopicStats>
  per_topic: Record<string, TopicStats>
  review: (Question & { chosen: number | null; correct: number; is_correct: boolean; explanation: string })[]
  late: boolean
  started: number
  submitted: number
  duration_used: number
  status: string
  note?: string
}

export type AssessmentKind = {
  id: string
  label: string
  sections: string[]
  categories: string[]
}

export type CatalogueTopic = {
  topic: string
  category: string
  skill: string
  count: number
  sections: string[]
  difficulties: Record<string, number>
}

export type AssessmentCatalogue = {
  total: number
  sections: Record<string, number>
  difficulties: Record<string, number>
  categories: Record<string, CatalogueTopic[]>
  topics: CatalogueTopic[]
  kinds: AssessmentKind[]
}

export type PracticeGap = {
  skill: string
  state?: string
  priority: 'required' | 'preferred'
  topics: string[]
  sections: string[]
  available: number
  count: number
  reason: string
}

export type PracticeAnalytics = {
  attempts: number
  submitted: number
  active: number
  average: number
  recent: AttemptSummary[]
  topics: (TopicStats & { topic: string; attempts: number })[]
  weak_topics: (TopicStats & { topic: string; attempts: number })[]
  improvements: { group: string; previous: number; latest: number; delta: number }[]
  next: { topic: string; section: string; category: string; available: number } | null
  note: string
  role: string
  diagnostics?: { visible_questions: number; sections: Record<string, number>; difficulties: Record<string, number>; kinds: AssessmentKind[] }
  gaps: PracticeGap[]
}

export type JobMatch = {
  score: number
  fit: number
  required_alignment: number | null
  preferred_alignment: number | null
  readiness: number | null
  career_relevance: number | null
  components: Record<string, number | null>
  weights: Record<string, number>
  matched: string[]
  partial: string[]
  missing: string[]
  missing_required: string[]
  partial_required: string[]
  missing_preferred: string[]
  explanation?: { formula: string; summary: string }
  prep_activities?: {
    skill: string
    reason: string
    title: string
    platform: string
    url: string
    type: string
    hours: number
  }[]
  remote_eligibility?: { scope: string; india_eligible: boolean | null; label: string }
  eligibility: {
    status: 'unknown' | 'check' | 'fails' | string
    reasons: string[]
    conditions: { condition: string; status: string; reason: string }[]
  }
  location_match: 'match' | 'mismatch' | 'unknown'
  employment_match: 'match' | 'mismatch' | 'unknown'
  reasons: string[]
}

export type Job = {
  id: string
  external_id?: string
  provider?: string
  company: string
  title?: string
  role: string
  role_id: string
  location: string
  employment_type?: string
  employment_label?: string
  work_mode?: string
  remote_eligibility?: { scope: string; india_eligible: boolean | null; label: string }
  mode: string
  experience: string
  education?: string
  required_skills?: string[]
  preferred_skills?: string[]
  salary: string
  posted: string
  deadline?: string | null
  deadline_bucket?: string | null
  skills: string[]
  description: string
  apply_url: string
  source: string
  retrieved?: string
  verified?: boolean
  verification?: 'synthetic' | 'user-imported' | 'provider'
  status?: string
  synthetic?: boolean
  saved: boolean
  live?: boolean
  is_stale?: boolean
  fetched?: number | null
  match: JobMatch
}

export type JobPreferences = {
  locations: string[]
  work_modes: string[]
  employment_types: string[]
  experience_levels?: string[]
  preferred_role_id: string
  include_remote: boolean
  notes?: string
}

export type JobFilters = {
  roles: [string, string][]
  locations: string[]
  modes: string[]
  work_modes?: string[]
  employment_types?: string[]
  sources?: string[]
  experience: string[]
}

export type LiveStatus = {
  enabled: boolean
  provider: string | null
  providers?: string[]
  ttl_hours: number
  board?: string | null
  boards?: string[]
  last_refreshed?: number | null
  stale?: boolean
}
export type JobsResponse = {
  total: number
  live_count: number
  synthetic_count?: number
  imported_count?: number
  jobs: Job[]
  filters: JobFilters
  live: LiveStatus
  preferences?: JobPreferences
  duplicates?: { id: string; kept: string; reason: string }[]
}

export type ApprovedExport = { id: string; analysis: string; revision: number; title: string; template: string; created: number }

export type Application = {
  deadline: string | null
  interview_date: string | null
  assessment_date: string | null
  export_id: string | null
  history: {status: string; created: number}[]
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

export type InterviewPrepQuestion = {
  kind: 'behavioural' | 'role' | 'resume' | 'gap'
  skill: string
  project?: string
  question: string
  guidance?: string
  reference: Record<string, string[]>
  followup: string
}

export type Interview = {
  role: string
  role_name: string
  platform: string
  platform_note: string
  checklist: string[]
  prep_questions: string[]
  behavioural: InterviewPrepQuestion[]
  role_specific: InterviewPrepQuestion[]
  resume_based: InterviewPrepQuestion[]
  questions: InterviewPrepQuestion[]
  ai: { enabled: boolean; used: boolean; note: string }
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
    keyword_score: number | null
    technical_readiness: number | null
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
  applications: { counts: Record<string, number>; total: number; upcoming_7d:number; overdue:number; upcoming:{id:string; field?:string; days:number; company:string; role:string; next_step:string; next_date:string}[] }
  interview: { planned: number; completed: number; cancelled: number; upcoming?: { id?: string; local_time?: string; role: string; role_name: string; scheduled: string; interviewer: string; days: number }[] }
  jobs: Job[]
  next_actions: string[]
}

export type AIStatus = { enabled: boolean; provider: string; model: string }
export type AIPolish = { provider: string; suggestions: { before: string; after: string; note: string; changed: boolean }[] }

const READ_CACHE_TTL_MS = 60_000
const READ_ONLY_POSTS = new Set([
  'assistant',
  'profile/compare-roles',
  'jobs/import/preview',
  'parse/resume',
  'parse/target',
  'practice/next',
])
const pendingReads = new Map<string, Promise<unknown>>()
const readCache = new Map<string, { data: unknown; expiresAt: number }>()
let cacheEpoch = 0

export function peekApiCache<T>(path: string): T | null {
  const entry = readCache.get(path)
  if (!entry) return null
  if (entry.expiresAt <= Date.now()) {
    readCache.delete(path)
    return null
  }
  return entry.data as T
}

export function clearApiCache(): void {
  cacheEpoch += 1
  pendingReads.clear()
  readCache.clear()
}

export function api<T>(path: string, method = 'GET', body?: unknown): Promise<T> {
  if (method !== 'GET') {
    pendingReads.clear()
    if (!READ_ONLY_POSTS.has(path)) {
      cacheEpoch += 1
      readCache.clear()
    }
    return request<T>(path, method, body)
  }
  const cached = peekApiCache<T>(path)
  if (cached !== null) return Promise.resolve(cached)
  const existing = pendingReads.get(path)
  if (existing) return existing as Promise<T>
  const epoch = cacheEpoch
  const pending = request<T>(path, method, body)
    .then((data) => {
      if (epoch === cacheEpoch) {
        readCache.set(path, { data, expiresAt: Date.now() + READ_CACHE_TTL_MS })
      }
      return data
    })
    .finally(() => {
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
    if (response.status === 401) clearApiCache()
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
