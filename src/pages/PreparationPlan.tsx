import { useEffect, useState } from 'react'
import { api, type Role, type MandatoryStates } from '../api'
import { Panel, ErrorNote, MandatoryBreakdown } from '../components'

type Preferences = {
  days: number; hours: number; period: string; deadline: string | null; mode: string;
  confidence: string; include_optional: boolean; effort: Record<string, number>; from_role: string | null; to_role: string | null
}
type Extension = { anchors: string[]; hours: number; project: string | null; scope: string; excerpt: string; task: string; deliverable: string }
type Task = {
  skill: string; mandatory: boolean; state: string; category: string; excerpt: string; reason: string;
  action: string; verification: string; hours: number; range: number[]; priority: number; priority_reasons: Record<string, number>; assessment: string; gain: number; projected: number;
  option: string; alternatives: string[]; prior: string[][]; foundations: string[]; requires: string[];
  extension: Extension; practice_answers: Record<string, number>
}
type Bundle = {
  selected: string[]; schedule: Record<string, number>; hours: number; mandatory: string[]; remaining: string[];
  optional: string[]; deferred: string[]; strategies: string[]; projected: number | null; delta: number | null
}
type Comparison = {
  from: string; to: string; common: string[]; mandatory: string[]; preferred: string[]; alternatives: string[];
  reusable: { skill: string; state: string; excerpt: string }[]; current: number | null; projections: (number | null)[];
  additional_hours: number; remaining_hours: number; nearest: { name: string; hours: number }[]; extensions: (Extension & { skill: string })[]
}
type Result = {
  budget: number; current: number | null; summary: MandatoryStates; optional_count: number;
  tasks: Task[]; demonstrated: Task[]; plans: Bundle[]; method: string; comparison: Comparison | null
}
const statuses = ['Not started', 'In progress', 'Completed (self-reported)', 'Awaiting verification']
const list = (values: string[]) => values.join(', ') || 'None'
const percent = (n: number | null) => n === null ? 'Insufficient requirements' : n + '%'

export default function PreparationPlan({ id, revision, roles, role, skills, go }: {
  id: string; revision: number; roles: Role[]; role: string; skills: string[]; go: (page: string) => void
}) {
  const path = 'analyses/' + id + '/preparation'
  const [prefs, setPrefs] = useState<Preferences>({
    days: 14, hours: 10, period: 'week', deadline: null, mode: 'mixed',
    confidence: 'unsure', include_optional: true, effort: {}, from_role: null, to_role: null
  })
  const [source, setSource] = useState(role)
  const [result, setResult] = useState<Result | null>(null)
  const [choice, setChoice] = useState(0)
  const [override, setOverride] = useState(skills[0] || '')
  const [progress, setProgress] = useState<Record<string, string>>({})
  const [busy, setBusy] = useState(true)
  const [error, setError] = useState('')
  useEffect(() => {
    let active = true
    api<{ preferences: Preferences | null; progress: Record<string, string> }>(path).then(data => {
      if (!active) return
      if (data.preferences) { setPrefs(data.preferences); setSource(data.preferences.from_role || role) }
      setProgress(data.progress)
    }).catch(async e => {
      const health = await api<{ preparation_version?: number }>('health').catch(() => null)
      if (active) setError(health && !health.preparation_version
        ? 'This server is running an earlier version. Restart PlacementPilot on this port to load Skill gaps.'
        : e.message)
    }).finally(() => { if (active) setBusy(false) })
    return () => { active = false }
  }, [path, role])
  function edit(values: Partial<Preferences>) {
    setPrefs({ ...prefs, ...values }); setResult(null); setChoice(0); setError('')
  }
  async function calculate() {
    setBusy(true); setError(''); setResult(null)
    try {
      const data = await api<Result>(path, 'POST', {
        ...prefs, from_role: prefs.to_role ? source : null,
        utc_offset: -new Date().getTimezoneOffset(), revision
      })
      setResult(data); setChoice(0)
    } catch (e) { setError((e as Error).message) } finally { setBusy(false) }
  }
  async function save(skill: string, status: string) {
    setBusy(true); setError('')
    try { await api(path, 'PATCH', { revision, skill, status }); setProgress({ ...progress, [skill]: status }) }
    catch (e) { setError((e as Error).message) } finally { setBusy(false) }
  }
  const plan = result?.plans[choice]
  const comparison = result?.comparison
  return <div className="stack preparation-plan">
    <Panel title="Preparation budget">
      <form onSubmit={e => { e.preventDefault(); void calculate() }}><fieldset disabled={busy}><div className="form-grid">
        <label>Available study days<input type="number" min="0" max="730" required value={Number.isNaN(prefs.days) ? '' : prefs.days} onChange={e => edit({ days: e.target.valueAsNumber })} /></label>
        <label>Deadline (optional)<input type="date" value={prefs.deadline || ''} onChange={e => edit({ deadline: e.target.value || null })} /></label>
        <label>Study hours<input type="number" min="0" max={prefs.period === 'week' ? 168 : 24} step="any" required value={Number.isNaN(prefs.hours) ? '' : prefs.hours} onChange={e => edit({ hours: e.target.valueAsNumber })} /></label>
        <label>Hours per<select value={prefs.period} onChange={e => edit({ period: e.target.value })}><option value="week">Week</option><option value="day">Day</option></select></label>
        <label>Learning mode<select value={prefs.mode} onChange={e => edit({ mode: e.target.value })}>{['mixed', 'practice', 'project'].map(m => <option key={m}>{m}</option>)}</select></label>
        <label>Confidence for time estimates<select value={prefs.confidence} onChange={e => edit({ confidence: e.target.value })}>{['unsure', 'comfortable', 'new'].map(m => <option key={m}>{m}</option>)}</select></label>
        <label>Compare from career<select value={source} onChange={e => { setSource(e.target.value); edit({}) }}>{roles.map(r => <option key={r.id} value={r.id}>{r.name}</option>)}</select></label>
        <label>Compare to career<select value={prefs.to_role || ''} onChange={e => edit({ to_role: e.target.value || null })}><option value="">Reviewed target only</option>{roles.map(r => <option key={r.id} value={r.id}>{r.name}</option>)}</select></label>
      </div>
        <label><input type="checkbox" checked={prefs.include_optional} onChange={e => edit({ include_optional: e.target.checked })} /> Include optional enhancements</label>
        {skills.length > 0 && <details><summary>Adjust a task estimate</summary><div className="form-grid">
          <label>Requirement<select value={override} onChange={e => setOverride(e.target.value)}>{skills.map(s => <option key={s}>{s}</option>)}</select></label>
          <label>Custom hours<input type="number" min="1" max="168" value={prefs.effort[override] ?? ''} onChange={e => {
            const effort = { ...prefs.effort }; if (e.target.value) effort[override] = Number(e.target.value); else delete effort[override]; edit({ effort })
          }} /></label></div></details>}
        <button type="submit">{busy ? 'Loading…' : 'Calculate preparation strategy'}</button></fieldset></form>
      <ErrorNote error={error} />
    </Panel>
    {result && plan && <>
      <Panel title="Preparation strategy">
        <p>Current technical readiness <strong>{percent(result.current)}</strong> · {result.optional_count} optional enhancements</p>
        <MandatoryBreakdown groups={result.summary} />
        <label>Strategy<select value={choice} onChange={e => setChoice(Number(e.target.value))}>{result.plans.map((b, i) => <option key={i} value={i}>{b.strategies.join(' / ')}</option>)}</select></label>
        <p><strong>{plan.hours} of {result.budget} available hours</strong> · Hypothetical readiness {percent(plan.projected)} · {result.method}</p>
        <p>Mandatory-first prioritizes required coverage. Maximum gain favors readiness points. Project-focused favors existing project work. Balanced also considers learning mode. Strategies with the same tasks share an option.</p>
        {Object.keys(plan.schedule).length ? <ol>{Object.entries(plan.schedule).map(([n, h]) => <li key={n}>{n} · {h} h{!plan.selected.includes(n) && ' · planning prerequisite'}</li>)}</ol> : <p>No preparation task fits this selection.</p>}
        {plan.remaining.length > 0 && <p>{plan.remaining.length} mandatory preparation tasks remain outside this bundle.</p>}
        <p>Mandatory addressed · {list(plan.mandatory)}<br />Remaining mandatory · {list(plan.remaining)}<br />Optional selected · {list(plan.optional)}</p>
        <details><summary>Deferred tasks and assumptions</summary><p>{list(plan.deferred)}</p>
          <p>Each projection assumes new, reviewed implementation evidence for the selected requirement. Existing project credit stays fixed. Hours estimate one exercise or deliverable. An assessment result or self-reported completion alone awards no résumé credit. Calculations run offline.</p></details>
      </Panel>
      <Panel title="Priority recommendations">
        {result.tasks.map(t => <details key={t.skill} className="evidence"><summary>{t.skill} · {t.category} · {t.hours} h</summary>
          <p>{t.mandatory ? 'Mandatory' : 'Preferred'} · {t.state} · Priority {t.priority} · Hypothetical gain {t.gain} points to {percent(t.projected)}</p>
          <p>{t.reason}</p><p>Priority factors · {Object.entries(t.priority_reasons).map(([name, value]) => name + ' +' + value).join(', ')}</p>{t.excerpt && <blockquote>{t.excerpt}</blockquote>}<p>{t.action}</p><p>{t.verification}</p>
          <p>Typical effort {t.range.join('–')} h · Strict preparation steps · {list([...t.requires, ...t.foundations])}</p>
          {t.prior.length > 0 && <p>Recommended prior knowledge · {list(t.prior.map(g => g.join(' or ')))}</p>}
          {t.alternatives.length > 1 && <p>Plan uses {t.option} from {t.skill}.</p>}
          <p>Topic knowledge check · {t.assessment}. Correct answers by topic · {Object.entries(t.practice_answers).map(([n, v]) => n + ' (' + v + ')').join(', ') || 'None recorded'}</p>
          <label>Task progress for {t.skill}<select disabled={busy} value={progress[t.skill] || statuses[0]} onChange={e => void save(t.skill, e.target.value)}>{statuses.map(s => <option key={s}>{s}</option>)}</select></label>
        </details>)}
        {!result.tasks.length && <p>{result.current === null ? 'Review target requirements to calculate a plan.' : 'All reviewed requirements have demonstrated evidence.'}</p>}
        {result.demonstrated.length > 0 && <details><summary>Demonstrated requirements</summary>{result.demonstrated.map(t => <p key={t.skill}><strong>{t.skill}</strong> · {t.excerpt}</p>)}</details>}
      </Panel>
      <Panel title="Future project work">{result.tasks.map(t => <details key={t.skill}><summary>{t.skill} · {t.extension.project || 'Standalone exercise'}</summary>
        {t.extension.project && <p>Compatible project evidence · {list(t.extension.anchors)}</p>}{t.extension.excerpt && <blockquote>{t.extension.excerpt}</blockquote>}<p>{t.extension.task}</p><p>{t.extension.deliverable}</p>
        <p>Prerequisites · {list([...t.requires, ...t.foundations])} · Extension estimate {t.extension.hours} h · Hypothetical gain {t.gain} points</p>
      </details>)}</Panel>
      {comparison && <Panel title="Career transition comparison"><h3>{comparison.from} → {comparison.to}</h3>
        <p>Shared requirements · {list(comparison.common)}<br />Additional mandatory · {list(comparison.mandatory)}<br />Additional preferred · {list(comparison.preferred)}<br />Alternative groups · {list(comparison.alternatives)}</p>
        <p>Additional mandatory exercises · {comparison.additional_hours} h. All remaining mandatory exercises · {comparison.remaining_hours} h before prerequisite time.</p>
        <p>Destination readiness {percent(comparison.current)} · With the selected strategy {percent(comparison.projections[choice])}</p>
        <details><summary>Reusable evidence and project opportunities</summary>{comparison.reusable.map(r => <p key={r.skill}>{r.skill} · {r.state} · {r.excerpt}</p>)}{comparison.extensions.map(r => <p key={r.skill}>{r.project} · {r.task}</p>)}</details>
        <p>Lowest estimated mandatory exercise time across other paths · {comparison.nearest.map(r => r.name + ' (' + r.hours + ' h)').join(', ')}</p>
      </Panel>}
      <div className="button-row"><button onClick={() => go('Practice')}>Open practice</button><button className="quiet" disabled={busy} onClick={async () => {
        setBusy(true); setError('')
        try {
          await api('analyses/' + id + '/roadmap', 'POST', {
            role, analysis_revision: revision, strategy: plan.strategies[0],
            preferences: { ...prefs, utc_offset: -new Date().getTimezoneOffset() }
          }); go('Roadmap')
        }
        catch (e) { setError((e as Error).message) } finally { setBusy(false) }
      }}>Generate selected roadmap</button></div>
    </>}
  </div>
}
