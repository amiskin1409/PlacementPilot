import { useEffect, useState } from 'react'
import type { Dashboard } from '../api'
import { api } from '../api'
import { Bar, CountUp, Empty, ErrorNote, Loading, Panel, Radar, Ring, Sparkline } from '../components'

const ICONS: Record<string, string> = {
  Profile: '▤',
  'Role match': '◎',
  'Mock tests': '⏱',
  Roadmap: '⌁',
  Applications: '▦',
  'Live interview': '◉',
}

export default function DashboardPage({
  refresh,
  go,
  openAnalysis,
}: {
  refresh: number
  go: (page: string) => void
  openAnalysis: (id: string, destination?: 'Analysis' | 'Roadmap') => void
}) {
  const [data, setData] = useState<Dashboard | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let live = true
    setError('')
    api<Dashboard>('dashboard')
      .then((value) => live && setData(value))
      .catch((err: Error) => live && setError(err.message))
    return () => {
      live = false
    }
  }, [refresh])

  if (error) return <ErrorNote error={error} />
  if (!data) return <Loading label="Calculating readiness…" />

  const trend = data.practice.recent.map((item) => item.percent)

  const savedResume = Boolean(data.profile.checks.find(check => check.label === 'Master résumé saved')?.pass)
  const target = data.analyses[0]
  const planId = data.roadmap.analysis
  function openRoadmap() {
    const id = planId ?? target?.id
    if (id) openAnalysis(id, 'Roadmap')
    else go('Prepare')
  }
  const upcoming = [
    ...(data.applications.upcoming ?? []).map((item) => ({
      key: `app-${item.id}-${item.field ?? item.next_step}`,
      days: item.days,
      sortTime: item.next_date,
      date: item.next_date,
      label: item.next_step,
      detail: `${item.company} · ${item.role}`,
    })),
    ...(data.interview.upcoming ?? []).map((item, index) => ({
      key: `interview-${item.id ?? index}`,
      days: item.days,
      sortTime: item.local_time ?? item.scheduled,
      date: (item.local_time ?? item.scheduled).slice(0, 10),
      label: 'Mock interview',
      detail: item.interviewer ? `${item.role_name} · ${item.interviewer}` : item.role_name,
    })),
  ].sort((a, b) => a.sortTime.localeCompare(b.sortTime))
  const steps = [
    { label: 'Résumé', done: savedResume, title: 'Add your résumé', detail: 'Upload your résumé or paste your experience to build your profile.', action: 'Open résumé', run: () => go('Profile') },
    { label: 'Target', done: Boolean(target), title: 'Choose a role to prepare for', detail: 'Compare your experience with a company notice or a role template.', action: 'Choose target', run: () => go('Prepare') },
    { label: 'Roadmap', done: Boolean(planId), title: 'Build your study plan', detail: target ? `Use the skill gaps in ${target.title} to plan your next study sessions.` : 'Generate a study plan from your target.', action: 'Open roadmap', run: openRoadmap },
    { label: 'Practice', done: data.practice.attempts > 0, title: 'Take your first timed test', detail: 'Set a baseline. Your results show which topics need another session.', action: 'Configure test', run: () => go('Practice') },
    { label: 'Applications', done: data.applications.total > 0, title: 'Track your first opportunity', detail: 'Record a role you found or choose one from matched jobs.', action: 'Open tracker', run: () => go('Tracker') },
  ]
  const next = steps.find(step => !step.done)
  return (
    <div className="stack">
      <header className="page-head"><div><p className="eyebrow">MY WORKSPACE</p><h1>Preparation overview</h1></div></header>
      <Panel className="hero journey-hero">
        <div className="hero-grid">
          <div className="hero-copy">
            <p className="hero-kicker">{next ? 'Your next step' : 'Continue preparing'}</p>
            <h2 className="hero-title">{next?.title ?? 'Review your progress'}</h2>
            <p className="lede">{next?.detail ?? 'Revisit your study plan and update the skills you have practised.'}</p>
            <button onClick={next?.run ?? steps[2].run}>{next?.action ?? 'Open roadmap'} →</button>
          </div>
          <div className="hero-viz"><Radar parts={data.readiness.parts} score={data.readiness.score} /><p className="hero-viz-cap">Readiness across six signals</p></div>
        </div>
        <ol className="journey-strip" aria-label="Preparation milestones">
          {steps.map(step => <li key={step.label} className={step.done ? 'done' : step === next ? 'current' : ''}>
            <span aria-hidden="true">{step.done ? '✓' : '○'}</span> {step.label}
            <span className="sr-only">{step.done ? ' complete' : ' pending'}</span>
          </li>)}
        </ol>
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
          title="Your strongest target matches"
          eyebrow="TAILORED RÉSUMÉS"
          actions={<button className="quiet" onClick={() => go('Prepare')}>New target</button>}
        >
          {data.analyses.length === 0 ? (
            <Empty title="Nothing analysed yet" action={<button onClick={() => go('Prepare')}>Compare a job description</button>}>
              Paste a placement notice to see required-skill coverage and ATS feedback.
            </Empty>
          ) : (
            <div className="stack-sm">
              {data.analyses.map((item) => (
                <button className="list-row" key={item.id} onClick={() => openAnalysis(item.id)}>
                  <span>
                    <strong>{item.title}</strong>
                    <small>Required keywords {item.required_score ?? '—'}% · target ATS {item.ats_score == null ? 'unavailable' : item.ats_score + '%'}</small>
                  </span>
                  <span className={`pill ${item.role_fit >= 60 ? 'good' : 'mid'}`}>{item.role_fit}% fit</span>
                </button>
              ))}
            </div>
          )}
        </Panel>

        <Panel
          title="Roles matching your profile"
          eyebrow="JOBS"
          actions={<button className="quiet" onClick={() => go('Jobs')}>See all</button>}
        >
          {data.jobs.length === 0 ? (
            <Empty title="No matches yet" action={<button onClick={() => go('Profile')}>Complete your profile</button>}>
              Add skills and projects to your profile first.
            </Empty>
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

      <div className="grid-2">
        <Panel
          title="Next up"
          eyebrow="YOUR SCHEDULE"
          actions={<button className="quiet" onClick={() => go('Tracker')}>Open tracker</button>}
        >
          {data.applications.overdue > 0 && (
            <p className="notice-row">{data.applications.overdue} {data.applications.overdue === 1 ? 'item is' : 'items are'} overdue. Update the tracker.</p>
          )}
          {upcoming.length === 0 ? (
            <Empty title="Nothing scheduled" action={<button onClick={() => go('Jobs')}>Find a role to track</button>}>
              Add a deadline, assessment or interview date in the tracker and it will appear here.
            </Empty>
          ) : (
            <div className="stack-sm">
              {upcoming.map((item) => (
                <div className="list-row" key={item.key}>
                  <span>
                    <strong>{item.label}</strong>
                    <small>{item.detail}</small>
                  </span>
                  <span className={`pill ${item.days < 0 ? 'low' : item.days === 0 ? 'mid' : 'info'}`}>
                    {item.days < 0 ? `Overdue · ${item.date}` : item.days === 0 ? 'Today' : item.date}
                  </span>
                </div>
              ))}
            </div>
          )}
        </Panel>

        <Panel
          title="Current roadmap"
          eyebrow="NEXT 4–8 WEEKS"
          actions={<button className="quiet" disabled={!planId && !target} onClick={openRoadmap}>
            Open roadmap
          </button>}
        >
          {data.roadmap.summary ? (
            <>
              <p>{data.roadmap.summary}</p>
              <Bar value={data.roadmap.progress.percent} label={`${data.roadmap.role_name ?? 'Roadmap'} progress`} />
            </>
          ) : (
            <Empty title="No study plan yet" action={<button onClick={() => go('Prepare')}>Choose a target</button>}>
              Generate a roadmap from your analysis to see weekly study blocks and project suggestions.
            </Empty>
          )}
        </Panel>
      </div>
    </div>
  )
}
