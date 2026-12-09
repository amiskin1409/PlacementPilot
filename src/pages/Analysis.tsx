import { useEffect, useState } from 'react'
import type { Analysis, AIPolish, InsightRow, Insights, Role } from '../api'
import { api } from '../api'
import { Bar, Empty, ErrorNote, Loading, Panel, Ring, StrengthTag, Tag } from '../components'

function SkillDecision({
  row,
  revision,
  busy,
  onSave,
}: {
  row: InsightRow
  revision: number
  busy: boolean
  onSave: (key: string, kind: string, detail: string, revision: number) => Promise<void>
}) {
  const [kind, setKind] = useState(row.decision.kind || 'unresolved')
  const [detail, setDetail] = useState(row.decision.detail || '')

  useEffect(() => {
    setKind(row.decision.kind || 'unresolved')
    setDetail(row.decision.detail || '')
  }, [row.skill, row.decision.kind, row.decision.detail])

  return (
    <article className="evidence">
      <div className="evidence-head">
        <div>
          <strong>{row.skill}</strong>
          <small>{row.category} · {row.source || 'No source'}</small>
        </div>
        <div className="tag-row">
          <StrengthTag strength={row.strength} />
          <Tag>{row.credit.toFixed(2)} / 1</Tag>
        </div>
      </div>
      {row.excerpt && <blockquote>{row.excerpt}<cite>{row.source}</cite></blockquote>}
      <p className="muted">{row.why}</p>
      {row.related > 0 && row.related_via && row.exact < 1 && (
        <p className="fine-print">Partial credit from related evidence: {row.related_via} ({row.related.toFixed(2)}).</p>
      )}
      <details open={Boolean(row.decision.kind && row.decision.kind !== 'unresolved')}>
        <summary>{row.decision.kind === 'confirmed' ? 'Confirmed evidence' : row.decision.kind === 'learning' ? 'Marked as a learning need' : 'Add or correct evidence'}</summary>
        <label>
          <span>Decision for {row.skill}</span>
          <select value={kind} onChange={(event) => setKind(event.target.value)}>
            <option value="unresolved">Leave unresolved</option>
            <option value="confirmed">Confirm real experience</option>
            <option value="learning">Mark as a learning need</option>
          </select>
        </label>
        {kind === 'confirmed' && (
          <label>
            <span>What did you build or do with {row.skill}?</span>
            <textarea
              rows={3}
              value={detail}
              onChange={(event) => setDetail(event.target.value)}
              placeholder={`Example: Built a ${row.skill} feature that…`}
            />
            <small>Name the skill and describe a concrete activity. Never add experience you cannot defend.</small>
          </label>
        )}
        <button
          disabled={busy || (kind === 'confirmed' && detail.trim().length < 10)}
          onClick={() => void onSave(row.skill, kind, detail, revision)}
        >Save decision</button>
      </details>
    </article>
  )
}

export default function AnalysisPage({
  id,
  role,
  go,
  reloadWorkspace,
}: {
  id: string
  role: Role | undefined
  go: (page: string) => void
  reloadWorkspace: () => Promise<void>
}) {
  const [analysis, setAnalysis] = useState<Analysis | null>(null)
  const [insight, setInsight] = useState<Insights | null>(null)
  const [tab, setTab] = useState('Overview')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [note, setNote] = useState('')
  const [polish, setPolish] = useState<AIPolish | null>(null)

  async function loadInsight() {
    const next = await api<Insights>(`analyses/${id}/insights?role=${role?.id ?? 'software-engineer'}`)
    setInsight(next)
  }

  useEffect(() => {
    let live = true
    setAnalysis(null)
    setInsight(null)
    setError('')
    Promise.all([
      api<Analysis>('analyses/' + id),
      api<Insights>(`analyses/${id}/insights?role=${role?.id ?? 'software-engineer'}`),
    ])
      .then(([nextAnalysis, nextInsight]) => {
        if (!live) return
        setAnalysis(nextAnalysis)
        setInsight(nextInsight)
      })
      .catch((err: Error) => live && setError(err.message))
    return () => {
      live = false
    }
  }, [id, role?.id])

  async function run(task: () => Promise<void>) {
    if (busy) return
    setBusy(true)
    setError('')
    setNote('')
    try {
      await task()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Request failed.')
    } finally {
      setBusy(false)
    }
  }

  async function decide(key: string, kind: string, detail: string, revision: number) {
    return run(async () => {
      const next = await api<Analysis>(`analyses/${id}`, 'PATCH', { action: 'decision', key, kind, detail, revision })
      setAnalysis(next)
      await loadInsight()
      await reloadWorkspace()
      setNote(kind === 'confirmed' ? `Evidence confirmed for ${key}.` : kind === 'learning' ? `${key} marked as a learning need.` : `Decision cleared for ${key}.`)
    })
  }

  async function approve(key: string, enabled: boolean, revision: number) {
    return run(async () => {
      const next = await api<Analysis>(`analyses/${id}`, 'PATCH', { action: 'approval', key, enabled, revision })
      setAnalysis(next)
      setNote(enabled ? 'Edit approved for this tailored version.' : 'Edit removed from this tailored version.')
    })
  }

  async function askAi() {
    const lines = analysis?.sections?.projects?.filter(Boolean) ?? []
    const fallback = ['Built a Java library tracker with SQL reporting for overdue books.']
    return run(async () => {
      const result = await api<AIPolish>('ai/polish', 'POST', { lines: lines.length ? lines : fallback, role: role?.id ?? 'software-engineer' })
      setPolish(result)
      setNote(result.provider === 'llm' ? 'AI provider responded.' : 'Offline rules used. Configure a key for AI wording.')
    })
  }

  if (error && !analysis) return <ErrorNote error={error} />
  if (!analysis || !insight) return <Loading label="Opening analysis…" />

  const tabs = ['Overview', 'Evidence', 'ATS', 'Tailored résumé']

  return (
    <div className="stack">
      <header className="page-head">
        <div>
          <p className="eyebrow">{analysis.kind} · {role?.name ?? 'selected role'}</p>
          <h1>{analysis.title}</h1>
          <p className="lede">Scores are explainable: every point comes from evidence you can review and correct.</p>
        </div>
        <div className="button-row">
          <button className="quiet" onClick={() => go('Roadmap')}>Generate roadmap</button>
          <a className="button" href={`/api/analyses/${id}/pdf`}>Download PDF</a>
        </div>
      </header>

      <ErrorNote error={error} />
      {(note || busy) && <p className="status">{busy ? 'Working…' : note}</p>}

      <div className="metric-strip">
        <div className="score-block">
          <Ring score={insight.role_fit} size={132} caption="role fit" />
          <div>
            <h2>{insight.role_fit >= 75 ? 'Strong match' : insight.role_fit >= 50 ? 'Promising, with gaps' : 'Needs focused work'}</h2>
            <p className="muted">Required coverage {insight.required_score ?? '—'}% · Preferred {insight.preferred_score ?? '—'}% · ATS {insight.ats.score}%</p>
          </div>
        </div>
        <div className="mini-grid">
          <div className="mini"><small>Required</small><strong>{insight.required_score ?? '—'}%</strong><Bar value={insight.required_score ?? 0} /></div>
          <div className="mini"><small>Preferred</small><strong>{insight.preferred_score ?? '—'}%</strong><Bar value={insight.preferred_score ?? 0} /></div>
          <div className="mini"><small>Evidence quality</small><strong>{insight.evidence_score}%</strong><Bar value={insight.evidence_score} /></div>
          <div className="mini"><small>Projects</small><strong>{insight.project_score}%</strong><Bar value={insight.project_score} /></div>
        </div>
      </div>

      <div className="tabs">
        {tabs.map((item) => (
          <button key={item} className={tab === item ? 'active' : 'quiet'} onClick={() => setTab(item)}>{item}</button>
        ))}
      </div>

      {tab === 'Overview' && (
        <div className="stack">
          <Panel title="Next best actions" eyebrow="COACHING">
            <ol className="actions">{insight.next_actions.map((action) => <li key={action}>{action}</li>)}</ol>
          </Panel>

          <div className="grid-2">
            <Panel title="Biggest gaps" eyebrow="PRIORITISE">
              {insight.gaps.length === 0 ? <Empty title="No gaps found">Move to practice tests and a live mock interview.</Empty> : (
                <div className="stack-sm">
                  {insight.gaps.map((gap) => (
                    <article className="gap" key={gap.skill}>
                      <div><strong>{gap.skill}</strong><Tag tone={gap.skill && insight.required.includes(gap.skill) ? 'low' : 'mid'}>{insight.required.includes(gap.skill) ? 'required' : 'preferred'}</Tag></div>
                      <p>{gap.why}</p>
                      {gap.related > 0 && <small>Partial credit from {gap.related_via}.</small>}
                    </article>
                  ))}
                </div>
              )}
            </Panel>
            <Panel title="Proven strengths" eyebrow="LEAD WITH THESE">
              {insight.strengths.length === 0 ? <p className="muted">No skill has strong evidence yet. Confirm project details in Evidence.</p> : (
                <div className="stack-sm">
                  {insight.strengths.map((row) => (
                    <div className="strength" key={row.skill}>
                      <div><strong>{row.skill}</strong><StrengthTag strength={row.strength} /></div>
                      <p>{row.excerpt || row.why}</p>
                    </div>
                  ))}
                </div>
              )}
            </Panel>
          </div>
        </div>
      )}

      {tab === 'Evidence' && (
        <div className="stack">
          <Panel title="Required skills" eyebrow="MUST HAVE">
            {insight.rows.filter((row) => insight.required.includes(row.skill)).map((row) => (
              <SkillDecision key={row.skill} row={row} revision={analysis.revision} busy={busy} onSave={decide} />
            ))}
          </Panel>
          <Panel title="Preferred skills" eyebrow="NICE TO HAVE">
            {insight.rows.filter((row) => insight.preferred.includes(row.skill) && !insight.required.includes(row.skill)).map((row) => (
              <SkillDecision key={row.skill} row={row} revision={analysis.revision} busy={busy} onSave={decide} />
            ))}
          </Panel>
        </div>
      )}

      {tab === 'ATS' && (
        <Panel title={`Résumé checks · ${insight.ats.score}/100`} eyebrow="ATS READINESS">
          <div className="check-list wide">
            {insight.ats.checks.map((check) => (
              <div key={check.key} className={check.pass ? 'check-ok' : 'check-todo'}>
                <span aria-hidden="true">{check.pass ? '✓' : '○'}</span>
                <span><strong>{check.label}</strong><br />{check.detail}</span>
              </div>
            ))}
          </div>
        </Panel>
      )}

      {tab === 'Tailored résumé' && (
        <div className="stack">
          <Panel title="Approve only what is true" eyebrow="TAILORED VERSION">
            <p className="muted">Your master profile never changes. Approved edits are applied only to this target's PDF.</p>
            {analysis.proposals.length === 0 ? <Empty title="No edits suggested">Confirm evidence in the Evidence tab to unlock fact additions.</Empty> : (
              <div className="stack-sm">
                {analysis.proposals.map((proposal) => (
                  <article className="proposal" key={proposal.key}>
                    <div className="proposal-head">
                      <strong>{proposal.label}</strong>
                      {proposal.key.startsWith('fact:') && <Tag tone="info">truthful addition</Tag>}
                    </div>
                    <div className="compare">
                      <div><small>Original</small><pre>{proposal.before || 'No supporting statement'}</pre></div>
                      <div><small>Proposed</small><pre>{proposal.after}</pre></div>
                    </div>
                    <label className="check">
                      <input
                        type="checkbox"
                        checked={analysis.approved.includes(proposal.key)}
                        disabled={busy}
                        onChange={(event) => void approve(proposal.key, event.target.checked, analysis.revision)}
                      />
                      Include this edit
                    </label>
                  </article>
                ))}
              </div>
            )}
            <div className="button-row">
              <a className="button" href={`/api/analyses/${id}/pdf`}>Download tailored PDF</a>
              <button className="quiet" disabled={busy} onClick={() => void askAi()}>Polish a bullet with AI</button>
            </div>
            {polish && (
              <div className="ai-box">
                <p className="eyebrow">{polish.provider === 'llm' ? 'AI SUGGESTION' : 'OFFLINE SUGGESTION'}</p>
                {polish.suggestions.map((suggestion) => (
                  <div key={suggestion.before} className="stack-sm">
                    <pre className="before">{suggestion.before}</pre>
                    <pre className="after">{suggestion.after}</pre>
                    <small>{suggestion.note}</small>
                  </div>
                ))}
              </div>
            )}
          </Panel>

          <Panel title="Target details" eyebrow="FROM THE NOTICE">
            {(['responsibilities', 'eligibility', 'deadlines'] as const).map((key) => (
              <div key={key}>
                <h3>{key}</h3>
                {analysis.target[key]?.filter(Boolean).length
                  ? analysis.target[key].filter(Boolean).map((line) => <p key={line}>{line}</p>)
                  : <p className="muted">Unknown</p>}
              </div>
            ))}
            <details><summary>Original text</summary><pre>{analysis.notice}</pre></details>
          </Panel>
        </div>
      )}
    </div>
  )
}
