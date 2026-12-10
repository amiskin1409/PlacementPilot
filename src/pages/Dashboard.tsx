import { useEffect, useState } from 'react'
import type { Dashboard, Role } from '../api'
import { api } from '../api'
import { Bar, CountUp, Empty, ErrorNote, Loading, Panel, Radar, Ring, Sparkline, Tag } from '../components'

const ICONS: Record<string, string> = {
  Profile: '▤',
  'Role match': '◎',
  'Mock tests': '⏱',
  Roadmap: '⌁',
  Applications: '▦',
  'Live interview': '◉',
}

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
  const trend = data.practice.recent.map((item) => item.percent)

  return (
    <div className="stack">
      <header className="page-head">
        <div>
          <p className="eyebrow">OVERVIEW</p>
          <h1>Placement readiness</h1>
          <p className="lede">One honest score across your résumé, practice tests, roadmap, applications and interviews.</p>
        </div>
        <button onClick={() => go('Practice')}>Take a mock test</button>
      </header>

      <Panel className="hero">
        <div className="hero-grid">
          <div className="hero-copy">
            <div className="hero-badges">
              <Tag tone="good">{data.readiness.band}</Tag>
              <span className="hero-kicker">Best fit: {roleName}</span>
            </div>
            <h2 className="hero-title">Your placement runway, one clear signal.</h2>
            <p className="lede">
              Every point is explainable and every next step is specific. Close the gaps you can prove, then rehearse until the interview feels routine.
            </p>
            <ol className="actions">
              {data.next_actions.map((action) => <li key={action}>{action}</li>)}
            </ol>
            <div className="button-row">
              <button onClick={() => go('Profile')}>Improve résumé</button>
              <button className="quiet" onClick={() => go('Jobs')}>Browse matched jobs</button>
            </div>
          </div>
          <div className="hero-viz">
            <Radar parts={data.readiness.parts} score={data.readiness.score} />
            <p className="hero-viz-cap">Weighted across six signals</p>
          </div>
        </div>
      </Panel>

      <div className="readiness-grid">
        {data.readiness.parts.map((part) => (
          <article className="readiness-card" key={part.label}>
            <div className="readiness-card-head">
              <span className="readiness-icon" aria-hidden="true">{ICONS[part.label] ?? '◇'}</span>
              <small>{part.label}</small>
              <span className="weight">{part.weight}% wt</span>
            </div>
            <strong><CountUp value={part.score} /></strong>
            <Bar value={part.score} />
          </article>
        ))}
      </div>

      <div className="grid-4">
        <article className="metric">
          <div className="metric-icon" aria-hidden="true">⏱</div>
          <small>Best mock test</small>
          <strong>{data.practice.attempts ? <><CountUp value={data.practice.best} />%</> : '—'}</strong>
          <span>{data.practice.attempts} attempt(s) submitted</span>
        </article>
        <article className="metric">
          <div className="metric-icon" aria-hidden="true">⌁</div>
          <small>Roadmap</small>
          <strong><CountUp value={data.roadmap.progress.percent} />%</strong>
          <span>{data.roadmap.progress.done}/{data.roadmap.progress.total} steps done</span>
        </article>
        <article className="metric">
          <div className="metric-icon" aria-hidden="true">▦</div>
          <small>Applications</small>
          <strong><CountUp value={data.applications.total} /></strong>
          <span>{data.applications.counts.interview ?? 0} in interview · {data.applications.counts.offer ?? 0} offer</span>
        </article>
        <article className="metric">
          <div className="metric-icon" aria-hidden="true">◉</div>
          <small>Mock interviews</small>
          <strong><CountUp value={data.interview.completed} /></strong>
          <span>{data.interview.planned} planned</span>
        </article>
      </div>

      <div className="grid-2">
        <Panel
          title="Practice trend"
          eyebrow="MOMENTUM"
          actions={<button className="quiet" onClick={() => go('Practice')}>New test</button>}
        >
          {trend.length >= 2 ? (
            <>
              <Sparkline values={trend} label="Score per attempt" />
              <div className="mini-grid" style={{ marginTop: '.9rem' }}>
                <div className="mini"><small>Best</small><strong>{Math.round(data.practice.best)}%</strong></div>
                <div className="mini"><small>Attempts</small><strong>{data.practice.attempts}</strong></div>
              </div>
            </>
          ) : (
            <Empty title={data.practice.attempts ? 'One attempt so far' : 'No baseline yet'} action={<button onClick={() => go('Practice')}>Start a timed test</button>}>
              {data.practice.attempts ? 'Take one more test to unlock your trend line.' : 'Your first score is a baseline, not a verdict.'}
            </Empty>
          )}
        </Panel>

        <Panel
          title="Profile completeness"
          eyebrow="FOUNDATION"
          actions={<button className="quiet" onClick={() => go('Profile')}>Edit</button>}
        >
          <div className="profile-score">
            <Ring score={data.profile.percent} size={96} caption="complete" />
            <div className="check-list">
              {data.profile.checks.map((check) => (
                <p key={check.label} className={check.pass ? 'check-ok' : 'check-todo'}>
                  <span aria-hidden="true">{check.pass ? '✓' : '○'}</span>{check.label}
                </p>
              ))}
            </div>
          </div>
        </Panel>
      </div>

      <div className="grid-2">
        <Panel
          title="Latest analyses"
          eyebrow="TAILORED RÉSUMÉS"
          actions={<button className="quiet" onClick={() => go('Targets')}>New target</button>}
        >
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

        <Panel
          title={`Top matches for ${roleName}`}
          eyebrow="JOBS"
          actions={<button className="quiet" onClick={() => go('Jobs')}>See all</button>}
        >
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
        <Panel title="Current roadmap" eyebrow="NEXT 4–8 WEEKS" actions={<button className="quiet" onClick={() => go('Roadmap')}>Open roadmap</button>}>
          <p>{data.roadmap.summary}</p>
          <Bar value={data.roadmap.progress.percent} label={`${data.roadmap.role_name ?? 'Roadmap'} progress`} />
        </Panel>
      )}
    </div>
  )
}
