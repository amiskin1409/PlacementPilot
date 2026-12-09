import { useEffect, useState } from 'react'
import type { Dashboard, Role } from '../api'
import { api } from '../api'
import { Bar, Empty, ErrorNote, Loading, Panel, Ring, Tag } from '../components'

export default function DashboardPage({
  roles,
  refresh,
  go,
  openAnalysis,
}: {
  roles: Role[]
  refresh: number
  go: (page: string) => void
  openAnalysis: (id: string) => void
}) {
  const [data, setData] = useState<Dashboard | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let live = true
    api<Dashboard>('dashboard')
      .then((value) => live && setData(value))
      .catch((err: Error) => live && setError(err.message))
    return () => {
      live = false
    }
  }, [refresh])

  if (error) return <ErrorNote error={error} />
  if (!data) return <Loading label="Calculating readiness…" />

  const roleName = roles.find((role) => role.id === data.recommended_role?.id)?.name ?? 'your target role'

  return (
    <div className="stack">
      <header className="page-head">
        <div>
          <p className="eyebrow">OVERVIEW</p>
          <h1>Placement readiness</h1>
          <p className="lede">One honest score across your résumé, practice tests, roadmap and applications.</p>
        </div>
        <button onClick={() => go('Practice')}>Take a mock test</button>
      </header>

      <Panel className="hero">
        <div className="hero-grid">
          <Ring score={data.readiness.score} size={156} caption="/ 100" />
          <div>
            <Tag tone="good">{data.readiness.band}</Tag>
            <h2 className="hero-title">Next best actions</h2>
            <ol className="actions">
              {data.next_actions.map((action) => <li key={action}>{action}</li>)}
            </ol>
            <div className="button-row">
              <button onClick={() => go('Profile')}>Improve résumé</button>
              <button className="quiet" onClick={() => go('Jobs')}>Browse matched jobs</button>
            </div>
          </div>
        </div>
      </Panel>

      <div className="grid-6">
        {data.readiness.parts.map((part) => (
          <article className="mini" key={part.label}>
            <small>{part.label} · {part.weight}%</small>
            <strong>{Math.round(part.score)}</strong>
            <Bar value={part.score} />
          </article>
        ))}
      </div>

      <div className="grid-2">
        <Panel title="Profile completeness" eyebrow="FOUNDATION" actions={<button className="quiet" onClick={() => go('Profile')}>Edit</button>}>
          <div className="profile-score">
            <Ring score={data.profile.percent} size={92} caption="complete" />
            <div className="check-list">
              {data.profile.checks.map((check) => (
                <p key={check.label} className={check.pass ? 'check-ok' : 'check-todo'}>
                  <span aria-hidden="true">{check.pass ? '✓' : '○'}</span>{check.label}
                </p>
              ))}
            </div>
          </div>
        </Panel>

        <Panel title="Recommended focus" eyebrow="ROLE FIT">
          {data.recommended_role ? (
            <>
              <h3>{data.recommended_role.name}</h3>
              <p>Your current profile fits this role best. Set it as your target and generate a tailored version.</p>
              <div className="button-row">
                <button onClick={() => go('Targets')}>Create target</button>
                <button className="quiet" onClick={() => go('Practice')}>Test yourself</button>
              </div>
            </>
          ) : (
            <Empty title="No profile yet" action={<button onClick={() => go('Profile')}>Add résumé</button>}>
              Add your education, projects and skills to unlock role matching.
            </Empty>
          )}
        </Panel>
      </div>

      <div className="grid-4">
        <article className="metric">
          <small>Best mock test</small>
          <strong>{data.practice.best ? `${Math.round(data.practice.best)}%` : '—'}</strong>
          <span>{data.practice.attempts} attempt(s)</span>
        </article>
        <article className="metric">
          <small>Roadmap</small>
          <strong>{data.roadmap.progress.percent}%</strong>
          <span>{data.roadmap.progress.done}/{data.roadmap.progress.total} steps</span>
        </article>
        <article className="metric">
          <small>Applications</small>
          <strong>{data.applications.total}</strong>
          <span>{data.applications.counts.interview ?? 0} in interview</span>
        </article>
        <article className="metric">
          <small>Mock interviews</small>
          <strong>{data.interview.completed}</strong>
          <span>{data.interview.planned} planned</span>
        </article>
      </div>

      <div className="grid-2">
        <Panel title="Latest analyses" eyebrow="TAILORED RÉSUMÉS" actions={<button className="quiet" onClick={() => go('Targets')}>New target</button>}>
          {data.analyses.length === 0 ? (
            <Empty title="Nothing analysed yet" action={<button onClick={() => go('Targets')}>Compare a job description</button>}>
              Paste a placement notice to see required-skill coverage and ATS feedback.
            </Empty>
          ) : (
            <div className="stack-sm">
              {data.analyses.map((item) => (
                <button className="list-row" key={item.id} onClick={() => openAnalysis(item.id)}>
                  <span>
                    <strong>{item.title}</strong>
                    <small>Required {item.required_score ?? '—'}% · ATS {item.ats_score}%</small>
                  </span>
                  <span className={`pill ${item.role_fit >= 60 ? 'good' : 'mid'}`}>{Math.round(item.role_fit)}% fit</span>
                </button>
              ))}
            </div>
          )}
        </Panel>

        <Panel title={`Top matches for ${roleName}`} eyebrow="JOBS" actions={<button className="quiet" onClick={() => go('Jobs')}>See all</button>}>
          {data.jobs.length === 0 ? (
            <Empty title="No matches yet">Add skills and projects to your profile first.</Empty>
          ) : (
            <div className="stack-sm">
              {data.jobs.map((job) => (
                <a className="list-row" key={job.id} href={job.apply_url} target="_blank" rel="noreferrer">
                  <span>
                    <strong>{job.role}</strong>
                    <small>{job.company} · {job.location} · {job.mode}</small>
                  </span>
                  <span className={`pill ${job.match.fit >= 60 ? 'good' : 'mid'}`}>{Math.round(job.match.fit)}%</span>
                </a>
              ))}
            </div>
          )}
        </Panel>
      </div>

      {data.roadmap.summary && (
        <Panel title="Current roadmap" eyebrow="NEXT 4–8 WEEKS">
          <p>{data.roadmap.summary}</p>
          <Bar value={data.roadmap.progress.percent} label={`${data.roadmap.role_name ?? 'Roadmap'} progress`} />
          <button className="quiet" onClick={() => go('Roadmap')}>Open roadmap</button>
        </Panel>
      )}
    </div>
  )
}
