import PreparationPlan from './PreparationPlan'
import { useEffect, useState } from 'react'
import type { Analysis, AIPolish, InsightRow, Insights, Review, ReviewChange, Role } from '../api'
import { api } from '../api'
import { AIStatusBadge, polishBullets, useAIStatus } from '../ai'
import { Bar, Empty, ErrorNote, FieldEditor, Loading, MandatoryBreakdown, JourneySteps, Panel, Ring, StrengthTag, Tag } from '../components'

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
          <Tag tone={row.keyword ? 'good' : 'low'}>{row.keyword ? 'Keyword found' : 'Keyword absent'}</Tag>
          {row.identity.status === 'provisional' && <Tag>Uncatalogued requirement</Tag>}
          {row.listed && <Tag tone="info">skills list</Tag>}
          <Tag>L{row.level} · {row.primary_state === 'verify' ? 'Requires verification' : row.evidence_state === 'academic' ? 'Academic knowledge' : row.level_label}</Tag>
          <StrengthTag strength={row.strength} />
          <Tag>{row.exact.toFixed(2)} / 1 direct evidence</Tag>
        </div>
      </div>
      {row.excerpt && <blockquote>{row.excerpt}<cite>{row.project || row.source}</cite></blockquote>}
      <p className="muted">{row.why}</p>
      {row.coaching && <p className="fine-print">{row.coaching.detail}</p>}
      {row.related > 0 && row.related_via && row.exact < 1 && (
        <p className="fine-print">Related experience to verify · {row.related_via} ({row.related.toFixed(2)}).</p>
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

type ScenarioScore = {current: number; projected: number; delta: number; coverage: number; remaining: string[]}
type ScenarioResult = ScenarioScore & {hours: number; comparison?: ScenarioScore}

function ReadinessSimulator({ id, insight, roles }: { id: string; insight: Insights; roles: Role[] }) {
  const [selected, setSelected] = useState<string[]>([])
  const [level, setLevel] = useState('project')
  const [compare, setCompare] = useState('')
  const [result, setResult] = useState<ScenarioResult | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  if (!insight.rows.length) return null

  async function calculate() {
    setBusy(true)
    setResult(null)
    setError('')
    try {
      const skills = Object.fromEntries(selected.map(skill => [skill, level]))
      setResult(await api<ScenarioResult>('analyses/' + id + '/simulate', 'POST', {
        skills, comparison_role: compare || null,
      }))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Simulation unavailable.')
    } finally {
      setBusy(false)
    }
  }

  return <details className="panel">
    <summary>Simulate a skill improvement</summary>
    <fieldset disabled={busy} onChange={() => setResult(null)}>
      <legend>Hypothetical improvements</legend>
      <label>Evidence to add<select value={level} onChange={event => setLevel(event.target.value)}>
        <option value="project">Demonstrated in a project</option><option value="mention">Listed as a skill</option>
      </select></label>
      {insight.rows.map(row => <label key={row.skill}>
        <input type="checkbox" checked={selected.includes(row.skill)} onChange={event =>
          setSelected(event.target.checked ? [...selected, row.skill] : selected.filter(skill => skill !== row.skill))} />
        {row.skill} · {insight.required.includes(row.skill) ? 'Required' : 'Preferred'}
      </label>)}
      <label>Compare another career path<select value={compare} onChange={event => setCompare(event.target.value)}>
        <option value="">Current target only</option>
        {roles.map(role => <option key={role.id} value={role.id}>{role.name}</option>)}
      </select></label>
      <button disabled={!selected.length} onClick={() => void calculate()}>{busy ? 'Calculating…' : 'Calculate projection'}</button>
    </fieldset>
    {error && <ErrorNote error={error} />}
    {result && <div aria-live="polite">
      <p>Current readiness {result.current}% · Hypothetical readiness {result.projected}% · Gain {result.delta} points</p>
      <p>Simulated coverage {result.coverage}% · Estimated preparation exercises including prerequisites: {result.hours} hours. Uses the current target’s saved effort settings.</p>
      <p>Remaining evidence gaps · {result.remaining.join(', ') || 'None'}</p>
      {result.comparison && <p>{roles.find(role => role.id === compare)?.name} · Current {result.comparison.current}% · Hypothetical {result.comparison.projected}%</p>}
    </div>}
  </details>
}

function TailoringSummary({ review, analysis, busy, onRestore }: {
  review: Review | null
  analysis: Analysis
  busy: boolean
  onRestore: () => Promise<void>
}) {
  if (!review?.tailoring) return null
  const tailoring = review.tailoring
  const approved = analysis.approved
  const orderKey = (key: string) => approved.includes(key) ? 'Approved for export' : 'Not applied yet'
  return <Panel title="Deterministic tailoring" eyebrow="ORDER · NORMALISE · COMPARE">
    <p className="muted">
      Only reviewed content is reordered or normalised. Missing target skills are never
      inserted, and your master profile is unchanged.
    </p>
    <div className="compare">
      <div><small>Original project order</small><ol>{tailoring.projects.original.map(title => <li key={title}>{title}</li>)}</ol></div>
      <div><small>Proposed project order</small><ol>{tailoring.projects.proposed.map(title => <li key={title}>{title}</li>)}</ol></div>
    </div>
    <p className="fine-print">Project order · {orderKey('order:projects')}</p>
    {tailoring.projects.moves.length > 0 && <details>
      <summary>Why each project moved</summary>
      <div className="stack-sm">
        {tailoring.projects.moves.map(move => <article className="change" key={move.title}>
          <strong>{move.title}</strong>
          <p>{move.reason}</p>
          {move.evidence[0] && <blockquote>{move.evidence[0]}</blockquote>}
          {move.skills.length > 0 && <small>Evidence: {move.skills.join(', ')}</small>}
        </article>)}
      </div>
    </details>}
    <div className="compare">
      <div><small>Original skills</small><pre>{tailoring.skills.original.join('\n') || 'No skills recorded'}</pre></div>
      <div><small>Proposed skills</small><pre>{tailoring.skills.lines.join('\n') || 'No skills recorded'}</pre></div>
    </div>
    <p className="fine-print">Skill order · {orderKey('order:skills')}</p>
    {tailoring.skills.normalised.length > 0 && <p className="fine-print">
      Spelling normalised · {tailoring.skills.normalised.map(item => item.before + ' → ' + item.after).join(', ')}
    </p>}
    {tailoring.skills.removed.length > 0 && <p className="fine-print">Duplicates removed · {tailoring.skills.removed.join(', ')}</p>}
    <div className="compare">
      <div><small>ATS estimate before</small><p>{tailoring.ats.before.score ?? 'Not available'}%</p></div>
      <div><small>ATS estimate after</small><p>{tailoring.ats.after.score ?? 'Not available'}%</p></div>
    </div>
    <p className="fine-print">{tailoring.ats.explanation}</p>
    <p className="fine-print">
      Career readiness unchanged · {tailoring.readiness.before ?? 'not calculated'}%.
      {' '}Ordering presentation cannot change evidence-backed readiness.
    </p>
    {tailoring.excluded.length > 0 && <details>
      <summary>Required skills deliberately not added</summary>
      <ul>{tailoring.excluded.map(item => <li key={item.skill}><strong>{item.skill}</strong> · {item.reason}</li>)}</ul>
    </details>}
    <div className="button-row">
      <button className="quiet" disabled={busy || !approved.some(key => key.startsWith('order:') || key.startsWith('dedupe:'))}
        onClick={() => void onRestore()}>Restore original order</button>
    </div>
  </Panel>
}

export default function AnalysisPage({
  id,
  role, roles,
  go,
  reloadWorkspace,
}: {
  id: string
  role: Role | undefined
  roles: Role[]
  go: (page: string) => void
  reloadWorkspace: () => Promise<void>
}) {
  const [targetDraft, setTargetDraft] = useState<Analysis['target'] | null>(null)
  const [compareIds, setCompareIds] = useState<string[]>(() => (roles || []).slice(0, 3).map(r => r.id))
  const [compareData, setCompareData] = useState<{
    id: string; name: string; readiness: number; fit: number;
    demonstrated: string[]; verify: string[]; missing: string[]; transferable: string[]; prep_hours: number
  }[] | null>(null)
  const [analysis, setAnalysis] = useState<Analysis | null>(null)
  const [insight, setInsight] = useState<Insights | null>(null)
  const [tab, setTab] = useState('Overview')
  const [projectOrder, setProjectOrder] = useState<number[] | null>(null)
  useEffect(() => setProjectOrder(null), [id, analysis?.revision])
  const [template, setTemplate] = useState("standard")
  const [omitted, setOmitted] = useState<string[]>([])
  useEffect(() => { setOmitted([]); setTemplate("standard") }, [id])
  const [exportComparison, setExportComparison] = useState<{label:string;before:number;after:number}[]>([])
  const [formatChanges, setFormatChanges] = useState<string[]>([])
  useEffect(() => { setExportComparison([]); setExported(null) }, [id, analysis?.revision, template, omitted, projectOrder])
  const [exported, setExported] = useState<number | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [note, setNote] = useState('')
  const [polish, setPolish] = useState<AIPolish | null>(null)
  const { status: aiStatus } = useAIStatus()
  const [review, setReview] = useState<Review | null>(null)
  const [reviewBusy, setReviewBusy] = useState(false)
  const [refName, setRefName] = useState('')
  const [refFit, setRefFit] = useState('')
  const [refAts, setRefAts] = useState('')
  const [refNotes, setRefNotes] = useState('')
  const [detailSection, setDetailSection] = useState('projects')
  const [detailText, setDetailText] = useState('')
  const [detailOld, setDetailOld] = useState('')

  async function loadInsight() {
    const next = await api<Insights>(`analyses/${id}/insights?role=${role?.id ?? 'software-engineer'}`)
    setInsight(next)
  }

  async function loadReview(force = false) {
    if (reviewBusy) return
    setReviewBusy(true)
    setError('')
    try {
      const value = await api<Review>(`analyses/${id}/review`, force ? 'POST' : 'GET')
      setReview(value)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not build the review.')
    } finally {
      setReviewBusy(false)
    }
  }

  useEffect(() => {
    let live = true
    setAnalysis(null)
    setInsight(null)
    setReview(null)
    setError('')
    Promise.all([
      api<Analysis>('analyses/' + id),
      api<Insights>(`analyses/${id}/insights?role=${role?.id ?? 'software-engineer'}`),
    ])
      .then(([nextAnalysis, nextInsight]) => {
        if (!live) return
        setAnalysis(nextAnalysis)
        setInsight(nextInsight)
        setRefName(nextAnalysis.reference?.name ?? '')
        setRefFit(nextAnalysis.reference?.fit == null ? '' : String(nextAnalysis.reference.fit))
        setRefAts(nextAnalysis.reference?.ats == null ? '' : String(nextAnalysis.reference.ats))
        setRefNotes(nextAnalysis.reference?.notes ?? '')
      })
      .catch((err: Error) => live && setError(err.message))
    return () => {
      live = false
    }
  }, [id, role?.id])

  useEffect(() => {
    if ((tab === 'Review' || tab === 'Improved résumé' || tab === 'Tailored résumé') && !review) void loadReview()
  }, [tab, id, review])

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

  async function revise(action: 'requirements' | 'refresh_profile') {
    if (!analysis) return
    return run(async () => {
      await api<Analysis>(`analyses/${id}`, 'PATCH', { action, revision: analysis.revision, target: targetDraft })
      const current = await api<Analysis>(`analyses/${id}`)
      setAnalysis(current)
      setTargetDraft(null)
      setReview(null)
      setPolish(null)
      setExported(null)
      await loadInsight()
      setNote('Comparison recalculated.')
    })
  }

  async function decide(key: string, kind: string, detail: string, revision: number) {
    return run(async () => {
      const next = await api<Analysis>(`analyses/${id}`, 'PATCH', { action: 'decision', key, kind, detail, revision })
      setAnalysis(next)
      setReview(null)
      await loadInsight()
      await reloadWorkspace()
      setNote(kind === 'confirmed' ? `Evidence confirmed for ${key}.` : kind === 'learning' ? `${key} marked as a learning need.` : `Decision cleared for ${key}.`)
    })
  }

  async function addDetail(section = detailSection, text = detailText) {
    if (!analysis || !text.trim()) return
    return run(async () => {
      const next = await api<Analysis>(`analyses/${id}`, 'PATCH', {
        action: 'detail',
        section,
        detail: text.trim(),
        old: detailOld,
        revision: analysis.revision,
      })
      setAnalysis(next)
      setDetailText('')
      setDetailOld('')
      setReview(null)
      await loadInsight()
      await reloadWorkspace()
      setNote(`${detailOld ? 'Updated the existing bullet' : 'Added'} ${text.trim().split('\n').filter(Boolean).length} line(s) in ${section}. Scores and review refreshed.`)
    })
  }

  async function importDetail(file: File) {
    const form = new FormData()
    form.append('file', file)
    const result = await api<{ raw: string }>('documents/text', 'POST', form)
    setDetailText(previous => [previous.trim(), result.raw.trim()].filter(Boolean).join('\n'))
    setNote(`Loaded ${file.name}. Edit the text, then add it to the résumé.`)
  }

  async function saveReference() {
    if (!analysis) return
    return run(async () => {
      const next = await api<Analysis>(`analyses/${id}`, 'PATCH', {
        action: 'reference',
        revision: analysis.revision,
        name: refName,
        fit: refFit === '' ? null : Number(refFit),
        ats: refAts === '' ? null : Number(refAts),
        notes: refNotes,
      })
      setAnalysis(next)
      await loadInsight()
      setNote('Checker comparison saved.')
    })
  }

  function useSuggestion(change: ReviewChange) {
    setDetailSection(change.section || 'projects')
    setDetailText(change.draft || '')
    setDetailOld(change.draft ? change.current : '')
    setTab('Review')
    window.scrollTo(0, 0)
  }

  async function approve(key: string, enabled: boolean, revision: number) {
    return run(async () => {
      const next = await api<Analysis>(`analyses/${id}`, 'PATCH', { action: 'approval', key, enabled, revision })
      setAnalysis(next)
      setNote(enabled ? 'Edit approved for this tailored version.' : 'Edit removed from this tailored version.')
    })
  }

  async function restoreTailoring() {
    if (!analysis) return
    return run(async () => {
      let next = analysis
      const reversible = next.proposals
        .map(item => item.key)
        .filter(key => key.startsWith('order:') || key.startsWith('dedupe:'))
      for (const key of reversible) {
        if (!next.approved.includes(key)) continue
        next = await api<Analysis>(`analyses/${id}`, 'PATCH', {
          action: 'approval', key, enabled: false, revision: next.revision,
        })
      }
      setAnalysis(next)
      setNote('Original project and skill order restored for this tailored version.')
    })
  }

  async function askAi() {
    const lines = (analysis?.proposals ?? []).filter(p => p.key.startsWith('bullet:')).map(p => p.before).filter(Boolean).slice(0, 12)
    if (!lines.length) return
    return run(async () => {
      const result = await polishBullets(lines, role?.id ?? 'software-engineer')
      setPolish(result)
      setNote(result.provider === 'llm' ? 'AI-assisted wording returned.' : 'Deterministic rules used for wording.')
    })
  }

  if (error && !analysis) return <ErrorNote error={error} />
  if (!analysis || !insight) return <Loading label="Opening analysis…" />

  const exporting = tab === 'Tailored résumé'
  const tabs = ['Overview', 'Skill gaps', 'Evidence', 'ATS', 'Review', 'Improved résumé', 'Compare careers']
  const coverage = (score: number | null) => score === null ? 'Not specified' : score + '%'

  function showTab(value: string) {
    setTab(value)
    setNote('')
    window.scrollTo(0, 0)
  }

  async function download() {
    await run(async () => {
      const approved = await api<{id:string;comparison:typeof exportComparison;format_changes:string[]}>(`analyses/${id}/approved-exports`, "POST", {revision: analysis!.revision, template, project_order: projectOrder, sections: Object.keys(analysis!.tailored).filter(name => !omitted.includes(name))})
      const response = await fetch(`/api/approved-exports/${approved.id}/pdf`)
      if (!response.ok || !response.headers.get('content-type')?.includes('application/pdf')) throw new Error('PDF export failed. Please try again.')
      const pdf = URL.createObjectURL(await response.blob())
      const link = document.createElement('a')
      link.href = pdf
      link.download = 'tailored-resume.pdf'
      link.click()
      window.setTimeout(() => URL.revokeObjectURL(pdf), 30000)
      setExportComparison(approved.comparison)
      setFormatChanges(approved.format_changes)
      setExported(analysis!.revision)
      setNote('Your PDF is ready. The browser download has started.')
    })
  }

  return (
    <div className="stack">
      <header className="page-head">
        <div>
          <p className="eyebrow">STEP {exporting ? 6 : 5} OF 6 · {analysis.kind}</p>
          <h1>{analysis.title}</h1>
          <p className="lede">{exporting ? 'Check the final text and download your tailored résumé.' : 'Review how your saved résumé matches the requirements you confirmed.'}</p>
        </div>
        <div className="button-row">
          {exporting ? <button className="quiet" onClick={() => showTab('Overview')}>Back to match</button> :
            <button onClick={() => showTab('Tailored résumé')}>Continue to export →</button>}
        </div>
      </header>

      <JourneySteps step={exporting ? 6 : 5} />
      <ErrorNote error={error} />
      {(note || busy) && <p className="status">{busy ? 'Working…' : note}</p>}

      {!exporting && <>
      {analysis.profile_changed && <section className="panel">
        <h3>Your reviewed résumé has changed</h3><p>This comparison uses an earlier snapshot. Refreshing replaces its résumé edits and clears its approvals.</p>
        <button disabled={busy} onClick={() => void revise('refresh_profile')}>Recalculate with current résumé</button>
      </section>}
      <details className="panel"><summary>Reviewed job requirements</summary>
        {targetDraft ? <><FieldEditor fields={targetDraft} onChange={setTargetDraft} />
          <p>Saving recalculates this target and clears its prior export approvals.</p>
          <button disabled={busy} onClick={() => void revise('requirements')}>Save revised requirements</button>
          <button className="quiet" onClick={() => setTargetDraft(null)}>Cancel</button></> :
          <><p>Mandatory · {analysis.target.required.join(', ') || 'None'}</p><p>Preferred · {analysis.target.preferred.join(', ') || 'None'}</p>
          <button onClick={() => setTargetDraft(analysis.target)}>Edit requirements</button></>}
      </details>
      {insight.eligibility.length > 0 && <details className="panel"><summary>Eligibility conditions</summary>
        <ul>{insight.eligibility.map((item, i) => <li key={i}><strong>{item.condition}</strong> · {item.status}<p>{item.reason || 'No explicit fact in the reviewed résumé.'}</p></li>)}</ul>
      </details>}
      <div className="metric-strip">
        <div className="score-block">
          {insight.readiness !== null && <Ring score={insight.role_fit} size={96} caption="keywords" />}
          <div>
            <h2>{insight.readiness === null ? 'Add target requirements to calculate fit' : insight.role_fit >= 80 ? 'Strong keyword match' : insight.role_fit >= 60 ? 'Promising, with gaps' : 'Needs focused work'}</h2>
            <p className="muted">
              Required keywords {coverage(insight.required_score)} · Preferred {coverage(insight.preferred_score)} ·
              Target-specific ATS estimate · {coverage(insight.ats.target_estimate)}
            </p>
            <p className="fine-print">
              Keyword coverage weights required skills three times as heavily as preferred skills.
              Evidence-based readiness also considers where and how you used each skill.
            </p>
          </div>
        </div>
        <div className="mini-grid">
          <div className="mini"><small>Required keywords</small><strong>{coverage(insight.required_score)}</strong><Bar value={insight.required_score ?? 0} /></div>
          <div className="mini"><small>Preferred keywords</small><strong>{coverage(insight.preferred_score)}</strong><Bar value={insight.preferred_score ?? 0} /></div>
          <div className="mini"><small>Evidence coverage</small><strong>{insight.evidence_score}%</strong><Bar value={insight.evidence_score} /></div>
          <div className="mini"><small>Projects</small><strong>{insight.project_score}%</strong><Bar value={insight.project_score} /></div>
        </div>
      </div>

      <div className="tabs">
        {tabs.map((item) => (
          <button key={item} className={tab === item ? 'active' : 'quiet'} onClick={() => setTab(item)}>{item}</button>
        ))}
      </div>

      <details className="panel">
        <summary>Evidence-based readiness · {coverage(insight.readiness)}</summary>
        <MandatoryBreakdown groups={insight.mandatory_status} />
        {insight.review_clauses.length > 0 && <div>
          <p>This score covers the reviewed skills. These clauses still need interpretation.</p>
          <ul>{insight.review_clauses.map((clause, index) => <li key={index}>{clause}</li>)}</ul>
        </div>}
        {insight.readiness === null
          ? <p>Not enough information yet. Missing required skills stay in the calculation, so add a target with at least one requirement.</p>
          : insight.readiness_components.map(item => (
            <p key={item.label}>
              {item.label} · {item.score}% · {item.original_weight} pts weighted to {(100 * item.weight).toFixed(1)}% of the applicable total
            </p>
          ))}
        <p className="fine-print">
          Weights are renormalised over the components that apply. An absent optional group
          is not treated as a failure, but a missing required skill always stays in the denominator.
        </p>
      </details>

      {(insight.unknown_requirements.length > 0 || insight.alternative_groups.length > 0) && (
        <Panel title="Requirement transparency" eyebrow="WHAT WAS KEPT">
          {insight.unknown_requirements.length > 0 && (
            <p>
              {insight.unknown_requirements.length} requirement(s) are outside the maintained
              catalogue and were kept with provisional IDs: {insight.unknown_requirements.map((skill) => <Tag key={skill}>{skill}</Tag>)}.
              They are still evaluated against your résumé; nothing is silently dropped.
            </p>
          )}
          {insight.alternative_groups.length > 0 && (
            <p className="fine-print">
              Alternatives: {insight.alternative_groups.join('; ')}. One option satisfies the group
              and the source text is preserved.
            </p>
          )}
        </Panel>
      )}

      <details className="panel"><summary>Verified practice answers for this target</summary>
        <p>{Object.entries(insight.verified_answers ?? {}).map(([topic, count]) => topic + " (" + count + ")").join(", ") ||
          'No matching correct first-attempt technical answers recorded.'}</p>
        <small>Correct answers are counted by topic for on-time submissions. Résumé scoring uses the reviewed document.</small>
      </details>
      <ReadinessSimulator key={id + analysis.revision} id={id} insight={insight} roles={roles} />

      </>}
      {tab === 'Skill gaps' && <PreparationPlan key={id + analysis.revision} id={id} revision={analysis.revision} roles={roles} role={role?.id || 'software-engineer'} skills={insight.gaps.map(r=>r.skill)} go={go} />}
      {tab === 'Overview' && (
        <div className="stack">
          {analysis.reference && <Panel title="Your checker comparison">
            <p>Reported results from {analysis.reference.name || 'your external checker'} are shown alongside Placement Pilot’s estimates.</p>
            {analysis.reference.fit != null && <p><strong>Role fit</strong> · {analysis.reference.fit}% reported · {insight.role_fit}% Placement Pilot</p>}
            {analysis.reference.ats != null && insight.ats.target_estimate !== null && <p><strong>ATS</strong> · {analysis.reference.ats}% reported · {insight.ats.score}% Placement Pilot</p>}
            {analysis.reference.notes && <details><summary>Report text or notes</summary><p style={{ whiteSpace: 'pre-wrap', overflowWrap: 'anywhere' }}>{analysis.reference.notes}</p></details>}
          </Panel>}
          <Panel title="Next best actions" eyebrow="COACHING">
            <ol className="actions">{insight.next_actions.map((action) => <li key={action}>{action}</li>)}</ol>
          </Panel>

          <Panel title="Résumé review and draft" eyebrow="PLUS, MINUS, NEXT EDIT">
            <p className="muted">
              See what is working, what is weak and a rewritten draft built only from facts you recorded.
              Editing prompts stay in the review. Download the draft after checking its wording.
            </p>
            <div className="button-row">
              <button onClick={() => setTab('Review')}>Open review</button>
              <button className="quiet" onClick={() => setTab('Improved résumé')}>Preview improved résumé</button>
              <a className="button quiet" href={`/api/analyses/${id}/resume.pdf`}>Download suggested PDF</a>
            </div>
          </Panel>

          <Panel title="Keyword match, line by line" eyebrow="WHY THIS PERCENTAGE">
            <p className="muted">
              Every target skill is checked against the reviewed résumé text. A skill
              listed in your skills section counts here even if it is not repeated
              in a project. Open Evidence to add a concrete activity.
            </p>
            {(['required', 'preferred'] as const).map((group) => {
              const skills = group === 'required' ? insight.required : insight.preferred
              const rows = skills.map(skill => insight.rows.find(row => row.skill === skill)).filter(Boolean) as InsightRow[]
              if (!rows.length) return null
              return (
                <div key={group} className="keyword-group">
                  <h3>{group === 'required' ? 'Required' : 'Preferred'} · {coverage(group === 'required' ? insight.required_score : insight.preferred_score)}</h3>
                  <div className="tag-row">
                    {rows.map(row => (
                      <Tag key={row.skill} tone={row.keyword ? (row.credit >= 0.75 ? 'good' : 'mid') : 'low'}>
                        {row.keyword ? '✓' : '✗'} {row.skill}
                        {!row.keyword && row.level > 0 ? ' (related wording in résumé)' : ''}
                      </Tag>
                    ))}
                  </div>
                </div>
              )
            })}
          </Panel>

          <div className="grid-2">
            <Panel title="Biggest gaps" eyebrow="PRIORITISE">
              {insight.gaps.length === 0 ? <Empty title="No gaps found">Move to practice tests and a live mock interview.</Empty> : (
                <div className="stack-sm">
                  {insight.gaps.map((gap) => (
                    <article className="gap" key={gap.skill}>
                      <div><strong>{gap.skill}</strong><Tag tone={gap.skill && insight.required.includes(gap.skill) ? 'low' : 'mid'}>{insight.required.includes(gap.skill) ? 'required' : 'preferred'}</Tag></div>
                      <p>{gap.coaching?.detail || gap.why}</p>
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
          <p className="fine-print">
            Evidence levels are strength of proof, not proficiency:
            L1 listed · L2 associated with a course, certificate or project stack ·
            L3 demonstrated in a concrete activity · L4 detailed evidence with a measurement or repository link.
            Repeated mentions never raise a level.
          </p>
          {insight.project_evidence.length > 0 && <Panel title="Evidence by project">
            {insight.project_evidence.map((project, index) => <details key={index}>
              <summary>{project.title}</summary>
              {project.evidence.map((edge, i) => <blockquote key={i}>
                {edge.excerpt}<cite>{edge.skill} · {edge.kind}</cite>
              </blockquote>)}
            </details>)}
          </Panel>}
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
        <div className="stack">
          <Panel title={`ATS-style checklist · ${coverage(insight.ats.target_estimate)}`} eyebrow="HEURISTIC, NOT A REAL ATS">
            <div className="ats-score-row">
              <Ring score={insight.ats.format_score} size={92} caption="format" />
              <div>
                <h3>Format and parse · {insight.ats.format_score}%</h3>
                <p className="muted">
                  The combined score gives 50% each to format and weighted target
                  keyword coverage. Mandatory and preferred groups have relative weights of 3 and 1. An absent group is omitted. With no target keywords, only format is scored.
                  Commercial ATS products use private rules and may count synonyms,
                  frequency or layout differently.
                </p>
                <p className="fine-print">Target keyword coverage · {coverage(insight.ats.keyword_score)}</p>
              </div>
            </div>
          </Panel>

          <Panel title="Compare with your checker" eyebrow="RECONCILE THE DIFFERENCE">
            <p className="muted">
              Run the same résumé and job through a checker you trust, then paste its
              numbers here. The difference is normal: we count keywords and a format
              checklist, not a vendor’s proprietary model.
            </p>
            <div className="form-grid">
              <label><span>Checker name</span><input value={refName} maxLength={150} placeholder="e.g. Resume Worded" onChange={event => setRefName(event.target.value)} /></label>
              <label><span>Reported fit (%)</span><input type="number" min={0} max={100} step="any" value={refFit} onChange={event => setRefFit(event.target.value)} /></label>
              <label><span>Reported ATS (%)</span><input type="number" min={0} max={100} step="any" value={refAts} onChange={event => setRefAts(event.target.value)} /></label>
            </div>
            <label><span>Report notes</span><textarea rows={3} value={refNotes} maxLength={100000} placeholder="Paste the checker’s summary or the lines it flagged." onChange={event => setRefNotes(event.target.value)} /></label>
            <div className="button-row">
              <button className="quiet" disabled={busy} onClick={() => void saveReference()}>Save comparison</button>
            </div>
            {(refFit !== '' || refAts !== '') && (
              <div className="check-list">
                {refFit !== '' && <p><strong>Fit</strong> · {refFit}% reported · {insight.role_fit}% this app · difference {Math.round(Number(refFit) - insight.role_fit)} points</p>}
                {refAts !== '' && insight.ats.target_estimate !== null && <p><strong>ATS</strong> · {refAts}% reported · {insight.ats.score}% this app · difference {Math.round(Number(refAts) - insight.ats.score)} points</p>}
              </div>
            )}
          </Panel>
          {(['format', 'keyword'] as const).map((group) => {
            const data = insight.ats[group]
            if (!data) return null
            return (
              <Panel key={group} title={group === 'format' ? 'Format and parse checks' : 'Keyword match'} eyebrow={`${data.score}%`}>
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>Check</th>
                        <th>Status</th>
                        <th>Explanation</th>
                        <th>Deduction</th>
                        <th>Recommended improvement</th>
                      </tr>
                    </thead>
                    <tbody>
                      {data.checks.map((check) => (
                        <tr key={check.key}>
                          <td><strong>{check.label}</strong></td>
                          <td><Tag tone={check.pass ? 'good' : 'mid'}>{check.pass ? 'Pass' : 'Needs fix'}</Tag></td>
                          <td>{check.detail}</td>
                          <td className="tabular-nums">{!check.pass && check.deducted_points != null ? `-${check.deducted_points} pts` : '0 pts'}</td>
                          <td>{!check.pass && check.fix ? check.fix : 'No change needed'}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </Panel>
            )
          })}
        </div>
      )}

      {tab === 'Review' && (
        <div className="stack">
          <Panel title="Add missing details" eyebrow="UPLOAD OR TYPE">
            <p className="muted">
              If the review says something is missing or asks for a result, add the
              real detail here. It is appended to the section you choose, then the
              scores, review and improved résumé refresh. Nothing is invented.
            </p>
            <div className="form-grid">
              <label>
                <span>Where should it go?</span>
                <select value={detailSection} onChange={event => setDetailSection(event.target.value)}>
                  <option value="projects">Projects</option>
                  <option value="experience">Experience / internship</option>
                  <option value="skills">Skills</option>
                  <option value="achievements">Achievements / certifications</option>
                  <option value="education">Education</option>
                  <option value="summary">Summary / profile</option>
                </select>
              </label>
              <label>
                <span>Upload supporting text</span>
                <small>PDF, DOCX or TXT. The text is loaded below for you to check.</small>
                <input
                  type="file"
                  accept=".pdf,.docx,.txt"
                  disabled={busy}
                  onChange={event => {
                    const file = event.target.files?.[0]
                    event.target.value = ''
                    if (file) void run(() => importDetail(file))
                  }}
                />
              </label>
            </div>
            <label>
              <span>{detailOld ? 'Corrected bullet' : 'Missing detail'}</span>
              <textarea
                rows={4}
                maxLength={4000}
                value={detailText}
                onChange={event => setDetailText(event.target.value)}
                placeholder={'Example: Built a Java library tracker used by 500 students.\nReduced report time by 40%.'}
              />
            </label>
            {detailOld && (
              <p className="status">
                This will replace the existing bullet: “{detailOld}”
                <button className="quiet" onClick={() => { setDetailOld(''); setDetailText('') }}>Cancel edit</button>
              </p>
            )}
            <div className="button-row">
              <button className="quiet" disabled={busy || !detailText.trim()} onClick={() => void addDetail()}>
                {detailOld ? 'Replace bullet in' : 'Add to'} {detailSection}
              </button>
            </div>
          </Panel>
          {reviewBusy && !review && <Loading label="Building your review…" />}
          {review && (
            <>
              <Panel title="What is working, what is not" eyebrow={review.provider === 'llm' ? 'AI-ASSISTED' : 'OFFLINE RULES'}>
                <div className="review-columns">
                  <div className="review-col plus">
                    <h3>Plus points</h3>
                    {review.plus.length === 0 ? <p className="muted">Add evidence to unlock strengths.</p> : review.plus.map((item) => (
                      <article key={item.title}>
                        <strong>{item.title}</strong>
                        <p>{item.detail}</p>
                        {item.evidence && <blockquote>{item.evidence}</blockquote>}
                      </article>
                    ))}
                  </div>
                  <div className="review-col minus">
                    <h3>Negative points</h3>
                    {review.minus.length === 0 ? <p className="muted">No major issues found.</p> : review.minus.map((item) => (
                      <article key={item.title}>
                        <strong>{item.title}</strong>
                        <Tag tone={item.severity === 'high' ? 'low' : 'mid'}>{item.severity}</Tag>
                        <p>{item.detail}</p>
                      </article>
                    ))}
                  </div>
                </div>
                <div className="button-row">
                  <button className="quiet" disabled={reviewBusy} onClick={() => void loadReview(true)}>
                    {reviewBusy ? 'Regenerating…' : 'Regenerate review'}
                  </button>
                </div>
              </Panel>
              <Panel title="What can be changed" eyebrow="SPECIFIC EDITS">
                {review.changes.length === 0 ? <Empty title="No changes suggested">Your résumé already fits this target well.</Empty> : (
                  <div className="stack-sm">
                    {review.changes.map((item) => (
                      <article className="change" key={item.where + item.current}>
                        <Tag tone="info">{item.where}</Tag>
                        <p className="change-before">{item.current}</p>
                        <p className="change-after">{item.suggested}</p>
                        <small>{item.reason}</small>
                        {item.section && (
                          <div className="button-row">
                            <button className="quiet" onClick={() => useSuggestion(item)}>
                              Edit this wording above
                            </button>
                          </div>
                        )}
                      </article>
                    ))}
                  </div>
                )}
              </Panel>
              <p className="fine-print">{review.notes.join(' ')}</p>
            </>
          )}
        </div>
      )}

      {tab === 'Compare careers' && (
        <Panel title="Compare up to 3 careers" eyebrow="CAREER SWITCH SIMULATOR">
          <div className="stack-sm">
            <p className="muted">Select up to three roles to compare evidence-backed readiness, transferable skills, missing requirements, and estimated preparation effort without changing your active target.</p>
            <div className="tag-row">
              {roles.slice(0, 12).map((r) => {
                const checked = compareIds.includes(r.id)
                return (
                  <label className="check inline" key={r.id}>
                    <input
                      type="checkbox"
                      checked={checked}
                      disabled={!checked && compareIds.length >= 3}
                      onChange={(e) => {
                        setCompareIds((cur) => e.target.checked ? [...cur, r.id].slice(0, 3) : cur.filter(x => x !== r.id))
                      }}
                    />
                    {r.name}
                  </label>
                )
              })}
            </div>
            <button
              type="button"
              disabled={busy || compareIds.length === 0}
              onClick={() => void run(async () => {
                const res = await api<{ roles: NonNullable<typeof compareData> }>('profile/compare-roles', 'POST', { role_ids: compareIds })
                setCompareData(res.roles)
              })}
            >
              Compare selected roles
            </button>
            {compareData && (
              <div className="grid-3">
                {compareData.map((item) => (
                  <article className="evidence" key={item.id}>
                    <div className="evidence-head">
                      <strong>{item.name}</strong>
                      <Tag tone={item.readiness >= 60 ? 'good' : 'mid'}>{item.readiness}% readiness</Tag>
                    </div>
                    <p className="fine-print">Skill fit: {item.fit}% · Est. prep: {item.prep_hours}h</p>
                    <p className="fine-print"><strong>Transferable:</strong> {item.transferable.join(', ') || 'None yet'}</p>
                    <p className="fine-print"><strong>Missing:</strong> {item.missing.join(', ') || 'None'}</p>
                  </article>
                ))}
              </div>
            )}
          </div>
        </Panel>
      )}

      {tab === 'Improved résumé' && (
        <Panel title="Suggested résumé" eyebrow="VERIFY EVERY LINE">
          {reviewBusy && !review ? <Loading label="Drafting the improved résumé…" /> : review ? (
            <>
              <p className="muted">
                {review.rewritten.title} · This draft only reuses facts already in your
                résumé. If a line still needs a number or detail, add it in the Review
                tab and regenerate.
              </p>
              {review.tailoring?.projects.changed && <p className="fine-print">
                Projects are ordered by evidence for this target. Your master profile keeps
                the original order; review or restore it in Tailored résumé.
              </p>}
              <div className="button-row">
                <a className="button" href={`/api/analyses/${id}/resume.pdf`}>Download suggested PDF</a>
                <button className="quiet" disabled={reviewBusy} onClick={() => void loadReview(true)}>Regenerate draft</button>
                <button className="quiet" onClick={() => setTab('Review')}>Add a missing detail</button>
              </div>
              <article className="draft">
                {([
                  ['header', 'Contact'], ['summary', 'Summary'], ['coursework', 'Coursework'], ['skills', 'Skills'], ['projects', 'Projects'],
                  ['experience', 'Experience'], ['education', 'Education'], ['achievements', 'Achievements'], ['certifications', 'Certifications'], ['other', 'Additional sections'],
                ] as const).map(([key, label]) => {
                  const lines = review.rewritten[key]
                  if (!lines?.length) return null
                  return (
                    <section key={key}>
                      <h3>{label}</h3>
                      {lines.map((line, index) => <p key={index}>{line}</p>)}
                    </section>
                  )
                })}
                {review.rewritten.to_learn.length > 0 && (
                  <section className="to-learn">
                    <h3>Required skills not found (not claimed)</h3>
                    <p className="fine-print">
                      These are target skills with no mention in your résumé. They are
                      deliberately not added to the draft. If you have real evidence,
                      add it in the Review tab; otherwise treat them as learning goals.
                    </p>
                    {review.rewritten.to_learn.map((line, index) => <p key={index}>{line}</p>)}
                  </section>
                )}
              </article>
            </>
          ) : <Empty title="No draft yet">Open Review to generate one.</Empty>}
        </Panel>
      )}

      {tab === 'Tailored résumé' && (
        <div className="stack">
          <TailoringSummary review={review} analysis={analysis} busy={busy} onRestore={restoreTailoring} />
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
                    {proposal.reason && <p className="fine-print">{proposal.reason}</p>}
                    {proposal.evidence && <blockquote>{proposal.evidence}</blockquote>}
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
            <div className="ai-row">
              <AIStatusBadge status={aiStatus} />
              <button className="quiet" disabled={busy || !analysis.proposals.some(p => p.key.startsWith('bullet:'))} onClick={() => void askAi()}>Polish a bullet with AI</button>
            </div>
            {polish && (
              <div className="ai-box">
                <p className="eyebrow">{polish.provider === 'llm' ? 'AI SUGGESTION' : 'OFFLINE SUGGESTION'}</p>
                {polish.suggestions.map((suggestion) => (
                  <div key={suggestion.before} className="stack-sm">
                    <pre className="before">{suggestion.before}</pre>
                    <pre className="after">{suggestion.after}</pre>
                    <small>{suggestion.note}</small>
                    {analysis.proposals.filter(p => p.key.startsWith('bullet:') && p.before === suggestion.before && p.after === suggestion.after).map(p =>
                      <button key={p.key} className="quiet" disabled={busy || analysis.approved.includes(p.key)} onClick={() => void approve(p.key,true,analysis.revision)}>
                        {analysis.approved.includes(p.key) ? 'Approved for this target' : 'Approve wording for this target'}</button>)}
                  </div>
                ))}
              </div>
            )}
          </Panel>

          <Panel title="Final résumé preview" eyebrow="APPROXIMATE DOCUMENT PREVIEW">
            <div className="tailor-split">
              <div className="stack-sm">
                <label>PDF layout <select value={template} onChange={e => setTemplate(e.target.value)}><option value="standard">Standard</option><option value="compact">Compact</option><option value="professional">Professional</option></select></label>
                <div className="tag-row" aria-label="Layout options">
                  {(['standard', 'compact', 'professional'] as const).map((t) => (
                    <button key={t} type="button" className={template === t ? '' : 'quiet'} onClick={() => setTemplate(t)}>
                      {t.charAt(0).toUpperCase() + t.slice(1)}
                    </button>
                  ))}
                </div>
                {analysis.project_blocks?.length > 1 && !omitted.includes('projects') && <fieldset><legend>Project order in PDF</legend>
                  {(projectOrder ?? analysis.project_blocks.map((_,i) => i)).map((index, position, order) => <div key={index} className="list-row">
                    <span>{analysis.project_blocks[index].title || 'Untitled project'}</span> <button className="quiet" disabled={!position} onClick={() => {
                      const next = [...order]
                      next.splice(position - 1, 0, next.splice(position, 1)[0])
                      setProjectOrder(next)
                    }}>Move up</button></div>)}</fieldset>}
                <fieldset><legend>Include sections</legend>{Object.entries(analysis.tailored).filter(([,lines]) => lines.some(line => line.trim())).map(([name]) =>
                  <label key={name}><input type="checkbox" checked={!omitted.includes(name)} onChange={e => setOmitted(e.target.checked ? omitted.filter(n => n !== name) : [...omitted, name])} />{name}</label>)}</fieldset>
                <div className="button-row">
                  <button disabled={busy} onClick={() => void download()}>Download tailored PDF</button>
                  <button className="quiet" disabled={busy} onClick={() => go('Roadmap')}>{exported === analysis.revision ? 'Continue to study plan →' : 'Open study plan'}</button>
                </div>
              </div>
              <div className="stack-sm">
                <p className="fine-print">Approximate text preview ({template} layout) — download the PDF for exact ReportLab typography and page breaks.</p>
                <article className={`draft resume-sheet layout-${template}`}>
                  {Object.entries(analysis.tailored).filter(([name, lines]) => !omitted.includes(name) && lines.some(line => line.trim())).map(([name, lines]) => (
                    <section key={name}>{name !== 'summary' && name !== 'header' && <h3>{name}</h3>}{(name === 'projects' && projectOrder ? projectOrder.flatMap(i => analysis.project_blocks[i]?.lines ?? []) : lines).map((line, index) => <p key={index}>{line}</p>)}</section>
                  ))}
                </article>
              </div>
            </div>
          </Panel>
          {exportComparison.length > 0 && <Panel title="Approved PDF comparison"><div className="table-wrap"><table><thead><tr><th>Measure</th><th>Original</th><th>Approved PDF</th></tr></thead>
            <tbody>{exportComparison.map(row => <tr key={row.label}><td>{row.label}</td><td>{row.before}%</td><td>{row.after}%</td></tr>)}</tbody></table></div>
            <p>{formatChanges.length ? 'Changed format checks · ' + formatChanges.join(', ') : 'The format checks stayed the same.'}</p></Panel>}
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
