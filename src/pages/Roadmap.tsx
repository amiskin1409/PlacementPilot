import { useEffect, useState } from 'react'
import type { Plan, Role } from '../api'
import { api, when } from '../api'
import { Bar, Empty, ErrorNote, Loading, Panel, Tag } from '../components'

export default function RoadmapPage({
  analysisId,
  roles,
  roleId,
  go,
}: {
  analysisId: string | null
  roles: Role[]
  roleId: string
  go: (page: string) => void
}) {
  const [plan, setPlan] = useState<Plan | null>(null)
  const [loading, setLoading] = useState(Boolean(analysisId))
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [note, setNote] = useState('')
  const [hours, setHours] = useState(8)
  const [target, setTarget] = useState('')
  const [chosenRole, setChosenRole] = useState(roleId)

  useEffect(() => {
    setChosenRole(roleId)
  }, [roleId])

  useEffect(() => {
    if (!analysisId) {
      setLoading(false)
      return
    }
    let live = true
    setLoading(true)
    setPlan(null)
    api<Plan[]>(`roadmaps?analysis=${analysisId}`)
      .then((plans) => {
        if (!live) return
        const current = plans[0]
        setPlan(current ?? null)
        if (current) {
          setHours(current.hours_per_week)
          setChosenRole(current.role)
          setTarget(current.target_date ?? '')
        }
      })
      .catch((err: Error) => {
        if (live) setError(err.message)
      })
      .finally(() => live && setLoading(false))
    return () => {
      live = false
    }
  }, [analysisId])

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

  function generate() {
    if (!analysisId) return
    return run(async () => {
      const next = await api<Plan>(`analyses/${analysisId}/roadmap`, 'POST', {
        role: chosenRole,
        hours_per_week: hours,
        target_date: target || null,
      })
      setPlan(next)
      setNote('Roadmap generated from your current evidence gaps.')
    })
  }

  function setStatus(stepId: string, status: 'todo' | 'doing' | 'done') {
    if (!plan) return
    return run(async () => {
      const next = await api<Plan>(`roadmaps/${plan.id}`, 'PATCH', { step_id: stepId, status })
      setPlan(next)
    })
  }

  if (!analysisId) {
    return (
      <div className="stack">
        <header className="page-head"><div><p className="eyebrow">ROADMAP</p><h1>Turn gaps into a plan</h1></div></header>
        <Empty title="Choose a target first" action={<button onClick={() => go('Prepare')}>Create a target</button>}>
          A roadmap is generated from the missing skills in one specific analysis.
        </Empty>
      </div>
    )
  }

  return (
    <div className="stack">
      <header className="page-head">
        <div>
          <p className="eyebrow">ROADMAP</p>
          <h1>{plan ? plan.role_name : 'Build your study plan'}</h1>
          <p className="lede">Ordered by role priority, with free resources, one mini project and a checkpoint per skill.</p>
        </div>
        <div className="button-row">
          <button className="quiet" onClick={() => go('Analysis')}>Back to analysis</button>
          {plan && <button className="quiet" disabled={busy} onClick={() => void generate()}>Regenerate</button>}
        </div>
      </header>

      <ErrorNote error={error} />
      {(note || busy) && <p className="status">{busy ? 'Working…' : note}</p>}

      <Panel title={plan ? 'Plan summary' : 'Generate a plan'} eyebrow={plan ? `${plan.hours_per_week} HOURS / WEEK` : 'SETTINGS'}>
        {plan ? (
          <>
            <div className="plan-summary">
              <div><small>Duration</small><strong>{plan.weeks} week(s)</strong></div>
              <div><small>Effort</small><strong>{plan.total_hours} hours</strong></div>
              <div><small>Target date</small><strong>{plan.target_date ? when(new Date(plan.target_date).getTime() / 1000) : 'Not set'}</strong></div>
              <div><small>Progress</small><strong>{plan.progress.percent}%</strong></div>
            </div>
            <Bar value={plan.progress.percent} label={`${plan.progress.done}/${plan.progress.total} steps done`} />
            <div className="tag-row">
              <Tag tone={plan.on_track ? 'good' : 'low'}>{plan.on_track ? 'On track' : 'Behind schedule'}</Tag>
              {plan.available_weeks !== null && <Tag tone="info">{plan.available_weeks} week(s) available</Tag>}
            </div>
            {plan.advice.map((item) => <p className="advice" key={item}>{item}</p>)}
          </>
        ) : (
          <>
            <p className="muted">Pick how much time you can realistically study each week. The plan uses open resources and one project per skill.</p>
            <div className="form-grid">
              <label><span>Role</span>
                <select value={chosenRole} onChange={(event) => setChosenRole(event.target.value)}>
                  {roles.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
                </select>
              </label>
              <label><span>Hours per week</span>
                <input type="number" min={2} max={40} value={hours} onChange={(event) => setHours(Number(event.target.value))} />
              </label>
              <label><span>Target date (optional)</span>
                <input type="date" value={target} onChange={(event) => setTarget(event.target.value)} />
              </label>
            </div>
            <button disabled={busy} onClick={() => void generate()}>Generate roadmap</button>
          </>
        )}
      </Panel>

      {loading && <Loading label="Building your roadmap…" />}

      {plan && plan.steps.length === 0 && (
        <Empty title="No skill gaps for this role">Take a timed test and book a live mock interview to keep improving.</Empty>
      )}

      {plan && plan.steps.length > 0 && (
        <div className="stack">
          {Array.from(new Set(plan.steps.map((step) => step.week))).map((week) => (
            <Panel key={week} title={`Week ${week}`} eyebrow="FOCUS">
              <div className="stack-sm">
                {plan.steps.filter((step) => step.week === week).map((step) => (
                  <article className={`step ${step.status}`} key={step.id}>
                    <div className="step-head">
                      <div>
                        <div className="tag-row">
                          <Tag tone={step.priority === 'required' ? 'low' : 'mid'}>{step.priority}</Tag>
                          <Tag>{step.category}</Tag>
                          <Tag>{step.estimated_hours} h</Tag>
                        </div>
                        <h3>{step.skill}</h3>
                        <p>{step.reason}</p>
                      </div>
                      <select value={step.status} disabled={busy} onChange={(event) => void setStatus(step.id, event.target.value as 'todo' | 'doing' | 'done')}>
                        <option value="todo">To do</option>
                        <option value="doing">In progress</option>
                        <option value="done">Done</option>
                      </select>
                    </div>
                    <div className="step-body">
                      <div>
                        <h4>Resources</h4>
                        <ul className="resources">
                          {step.resources.map((resource) => (
                            <li key={resource.url}>
                              <a href={resource.url} target="_blank" rel="noreferrer">{resource.title}</a>
                              <small>{resource.platform} · {resource.type} · ~{resource.hours}h</small>
                            </li>
                          ))}
                        </ul>
                      </div>
                      <div>
                        <h4>Prove it with a project</h4>
                        <p><strong>{step.project.title}</strong></p>
                        <p className="muted">{step.project.brief}</p>
                        {step.project.milestones && <details>
                          <summary>Project milestones and evaluation</summary>
                          <p>{step.project.scope} · {step.project.role}</p>
                          <p>Gaps addressed · {step.project.target_skills?.join(', ')}</p>
                          <p>Suggested stack · {step.project.stack?.join(', ')}</p>
                          <ol>{step.project.milestones.map(item => <li key={item}>{item}</li>)}</ol>
                          <p>{step.project.delivery}</p><p>{step.project.checkpoint}</p>
                          <p>Interview question · {step.project.interview}</p>
                        </details>}
                      </div>
                    </div>
                    <p className="checkpoint">✓ {step.checkpoint}</p>
                  </article>
                ))}
              </div>
            </Panel>
          ))}
        </div>
      )}
      {plan && <div className="button-row"><button onClick={() => go('Practice')}>Continue to timed practice →</button></div>}
    </div>
  )
}
