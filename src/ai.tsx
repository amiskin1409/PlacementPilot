import { useCallback, useEffect, useRef, useState } from 'react'

/**
 * Dedicated optional-AI client. Kept separate from src/api.ts so Jobs work on
 * the shared client does not conflict with AI integration. Every request is
 * same-origin; the server owns provider configuration and never exposes keys.
 */
export class AIRequestError extends Error {
  status: number
  constructor(message: string, status: number) {
    super(message)
    this.name = 'AIRequestError'
    this.status = status
  }
}

async function request<T>(path: string, method = 'GET', body?: unknown): Promise<T> {
  const response = await fetch('/api/' + path, {
    method,
    headers: body ? { 'Content-Type': 'application/json' } : {},
    body: body ? JSON.stringify(body) : undefined,
  })
  if (!response.ok) {
    const payload = await response.json().catch(() => ({}))
    const detail = typeof payload?.detail === 'string' ? payload.detail : ''
    throw new AIRequestError(detail || `Optional AI request failed (${response.status}).`, response.status)
  }
  return response.json() as Promise<T>
}

export type AIStatus = { enabled: boolean; availability?: string; provider: string; model: string }

export type AIPolish = {
  provider: string
  suggestions: { before: string; after: string; note: string; changed: boolean }[]
}

export type AISummarySource = [string, string]
export type AISummarySuggestion = {
  text: string
  label: string
  requires_approval: boolean
  provider: string
  sources?: AISummarySource[]
}

export type AIRequirementSuggestion = {
  clause: string
  skill: string
  span?: string
  canonical?: string
  canonical_id?: string | null
}
export type AIRequirementUncertain = { clause: string; span: string; reason: string }
export type AIRequirementReview = {
  mode: 'offline' | 'fallback' | 'hybrid'
  suggestions: AIRequirementSuggestion[]
  uncertain?: AIRequirementUncertain[]
}

export type AILearningRecommendation = {
  activity_id: string
  skill: string
  mandatory: boolean
  category: string
  state: string
  hours: number
  gain: number
  priority: number
  requires: string[]
  explanation: string
}
export type AILearningResponse = {
  provider: 'rules' | 'llm'
  enabled: boolean
  analysis_id: string
  revision: number
  budget: number
  plan: { strategies: string[]; hours: number; mandatory: string[]; projected: number | null }
  recommendations: AILearningRecommendation[]
  note: string
}

// Mounted panels share an in-flight availability check and 30s session cache.
const AI_STATUS_TTL_MS = 30_000
let statusPromise: Promise<AIStatus> | null = null
let cachedStatus: { value: AIStatus; expiresAt: number } | null = null
let statusEpoch = 0

export function peekAIStatus(): AIStatus | null {
  if (!cachedStatus) return null
  if (cachedStatus.expiresAt <= Date.now()) {
    cachedStatus = null
    return null
  }
  return cachedStatus.value
}

export function aiStatus(): Promise<AIStatus> {
  const hit = peekAIStatus()
  if (hit) return Promise.resolve(hit)
  if (!statusPromise) {
    const epoch = statusEpoch
    statusPromise = request<AIStatus>('ai/status')
      .then((value) => {
        if (epoch === statusEpoch) {
          cachedStatus = { value, expiresAt: Date.now() + AI_STATUS_TTL_MS }
        }
        return value
      })
      .finally(() => {
        statusPromise = null
      })
  }
  return statusPromise
}

export function invalidateAIStatus(): void {
  statusEpoch += 1
  statusPromise = null
  cachedStatus = null
}

export function useAIStatus() {
  const [status, setStatus] = useState<AIStatus | null>(() => peekAIStatus())
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(() => !peekAIStatus())
  const [attempt, setAttempt] = useState(0)
  const reload = useCallback(() => {
    invalidateAIStatus()
    setAttempt((value) => value + 1)
  }, [])
  useEffect(() => {
    let live = true
    const hit = peekAIStatus()
    if (hit) {
      setStatus(hit)
      setLoading(false)
      return () => { live = false }
    }
    setLoading(true)
    setError('')
    aiStatus()
      .then((value) => { if (live) setStatus(value) })
      .catch((err) => { if (live) setError(err instanceof Error ? err.message : 'AI availability is unknown.') })
      .finally(() => { if (live) setLoading(false) })
    return () => {
      live = false
    }
  }, [attempt])
  return { status, error, loading, reload }
}

export function aiMessage(error: unknown, fallback = 'The optional AI request failed.'): string {
  if (error instanceof AIRequestError) {
    if (error.status === 503) return 'Local AI is not available right now. Rules-based results still work.'
    if (error.status === 409) return 'The reviewed target changed. Reopen this analysis to continue.'
    if (error.status === 404) return 'This analysis is no longer available to your account.'
    if (error.status === 422) return error.message || 'Review the saved preparation preferences.'
    return error.message
  }
  return error instanceof Error ? error.message : fallback
}

export function requirementReview(clauses: string[]): Promise<AIRequirementReview> {
  return request<AIRequirementReview>('ai/requirements', 'POST', { clauses })
}

export function polishBullets(lines: string[], role: string): Promise<AIPolish> {
  return request<AIPolish>('ai/polish', 'POST', { lines, role })
}

export function summarySuggestion(sections: Record<string, string[]>): Promise<AISummarySuggestion> {
  return request<AISummarySuggestion>('profile/summary-suggestion', 'POST', { sections })
}

export function learningRecommendations(analysisId: string, revision: number): Promise<AILearningResponse> {
  return request<AILearningResponse>('ai/learning', 'POST', { analysis_id: analysisId, revision })
}

export function AIStatusBadge({ status, compact = false }: { status: AIStatus | null; compact?: boolean }) {
  if (!status) return null
  const label = status.availability === "configured" ? "AI configured" : "AI ready"
  const detail = status.enabled
    ? `AI provider configured (${status.provider}${status.model ? ': ' + status.model : ''})`
    : 'Rules-only mode. Optional local AI is off.'
  return (
    <span className={`ai-status ${status.enabled ? 'on' : 'off'}`} title={detail} role="status">
      <span className="dot" aria-hidden="true" />
      {status.enabled
        ? (compact ? label : `${label} · ${status.model || status.provider}`)
        : (status.availability === 'unavailable' ? 'AI unavailable · Rules only' : compact ? 'Rules only' : 'Rules-only mode')}
    </span>
  )
}

/**
 * Optional summary draft for the résumé editor. The suggestion is never saved
 * by this component; applying only updates the caller's local draft.
 */
export function SummaryAssistant({
  sections,
  disabled,
  onApply,
}: {
  sections: Record<string, string[]>
  disabled?: boolean
  onApply: (text: string) => void
}) {
  const { status, error: statusError, loading, reload } = useAIStatus()
  const [suggestion, setSuggestion] = useState<AISummarySuggestion | null>(null)
  const [draftText, setDraftText] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [applied, setApplied] = useState(false)
  const seq = useRef(0)
  const signature = JSON.stringify(Object.entries(sections).filter(([section]) => section !== "summary"))
  const current = (sections.summary ?? []).map((line) => line.trim()).filter(Boolean)

  // Discard a pending suggestion if the résumé draft changes while it loads.
  useEffect(() => {
    seq.current += 1
    setBusy(false)
    setSuggestion(null)
    setDraftText('')
    setApplied(false)
  }, [signature])
  useEffect(() => () => { seq.current += 1 }, [])

  async function generate() {
    if (busy) return
    const request = ++seq.current
    setBusy(true)
    setError('')
    setApplied(false)
    try {
      const result = await summarySuggestion(sections)
      if (request !== seq.current) return
      setSuggestion(result)
      setDraftText(result.text || '')
    } catch (err) {
      if (request !== seq.current) return
      setSuggestion(null)
      setDraftText('')
      setError(aiMessage(err, 'Could not generate a summary suggestion. Write your own summary.'))
    } finally {
      if (request === seq.current) setBusy(false)
    }
  }

  function apply() {
    const text = draftText.trim()
    if (!text) return
    onApply(text)
    setApplied(true)
  }

  function reject() {
    seq.current += 1
    setSuggestion(null)
    setDraftText('')
    setApplied(false)
  }

  const ready = Boolean(status?.enabled)
  return (
    <details className="ai-panel">
      <summary>Optional: generate a summary suggestion</summary>
      <p className="fine-print">
        The suggestion is built only from lines already in your résumé. Nothing is saved
        until you approve it and save the master résumé.
      </p>
      {loading && <p role="status">Checking local AI availability…</p>}
      {statusError && (
        <div className="ai-note" role="status">
          <p>AI availability could not be checked. You can still write your own summary.</p>
          <button type="button" className="quiet" onClick={reload}>Retry availability check</button>
        </div>
      )}
      {status && !status.enabled && (
        <p className="ai-note" role="status">
          Local AI is off. Write your own summary; the rest of the app stays fully offline.
        </p>
      )}
      <div className="ai-row">
        <AIStatusBadge status={status} />
        <button
          type="button"
          className="quiet"
          disabled={disabled || busy || loading || !ready}
          onClick={() => void generate()}
        >
          {busy ? 'Generating…' : suggestion ? 'Generate again' : error ? 'Try again' : 'Generate summary suggestion'}
        </button>
      </div>
      {error && <p className="error" role="alert">{error}</p>}
      {suggestion && (
        <div className="summary-suggestion" aria-live="polite">
          <p className="eyebrow">{suggestion.provider === 'llm' ? 'AI SUGGESTION' : 'SUGGESTION'}</p>
          <div className="summary-compare">
            <div>
              <small>Current summary</small>
              <p>{current.length ? current.join(' ') : 'No summary yet.'}</p>
            </div>
            <div>
              <small>Suggested summary</small>
              {suggestion.text ? (
                <textarea
                  aria-label="Suggested summary text"
                  rows={3}
                  value={draftText}
                  onChange={(event) => { setDraftText(event.target.value); setApplied(false) }}
                />
              ) : (
                <p>{suggestion.label}</p>
              )}
            </div>
          </div>
          {suggestion.sources && suggestion.sources.length > 0 && (
            <div className="summary-sources">
              <small>Supporting source lines</small>
              <ul>
                {suggestion.sources.map(([section, line], index) => (
                  <li key={section + index + line}><span className="pill info">{section}</span> {line}</li>
                ))}
              </ul>
            </div>
          )}
          {suggestion.text && !applied && (
            <div className="button-row">
              <button type="button" disabled={busy || !draftText.trim()} onClick={apply}>Use suggestion in draft</button>
              <button type="button" className="quiet" onClick={reject}>Reject</button>
            </div>
          )}
          {applied && (
            <p role="status">
              Suggestion added to your draft. Edit it if needed, then save the master résumé.
            </p>
          )}
        </div>
      )}
    </details>
  )
}
