import { useEffect, useState, type ReactNode } from 'react'
import {
  ArrowRight,
  Briefcase,
  Check,
  Circle,
  FileText,
  KanbanSquare,
  Map as MapIcon,
  Mic,
  Target,
  Timer,
} from 'lucide-react'
import type { Dashboard } from '../api'
import { api, peekApiCache } from '../api'
import { Bar, CountUp, Empty, ErrorNote, Panel, Radar, Ring, SkeletonBlock, Sparkline } from '../components'

const ICONS: Record<string, ReactNode> = {
  Profile: <FileText size={15} strokeWidth={1.8} />,
  'Role match': <Target size={15} strokeWidth={1.8} />,
  'Mock tests': <Timer size={15} strokeWidth={1.8} />,
  Roadmap: <MapIcon size={15} strokeWidth={1.8} />,
  Applications: <KanbanSquare size={15} strokeWidth={1.8} />,
  'Live interview': <Mic size={15} strokeWidth={1.8} />,
}

export default function DashboardPage({
  refresh,
  target,
  go,
  openAnalysis,
}: {
  refresh: number
  target?: { id: string; title: string }
  go: (page: string) => void
  openAnalysis: (id: string, destination?: 'Analysis' | 'Roadmap') => void
}) {
  const [data, setData] = useState<Dashboard | null>(() => peekApiCache<Dashboard>('dashboard'))
  const [error, setError] = useState('')
  const [askText, setAskText] = useState('')
  const [askBusy, setAskBusy] = useState(false)
  const [askError, setAskError] = useState('')
  const [askReply, setAskReply] = useState<{ answer: string; provider: string; sources: string[]; links: { label: string; page: string }[] } | null>(null)

  async function askAssistant(question: string) {
    const q = question.trim()
    if (q.length < 2) return
    setAskBusy(true)
    setAskError('')
    try {
      const res = await api<{ answer: string; provider: string; sources: string[]; links: { label: string; page: string }[] }>(
        'assistant', 'POST', { question: q, analysis_id: target?.id ?? null },
      )
      setAskReply(res)
    } catch (err) {
      setAskError(err instanceof Error ? err.message : 'Assistant unavailable.')
    } finally {
      setAskBusy(false)
    }
  }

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
  if (!data) return <SkeletonBlock label="Calculating readiness…" />

  const trend = data.practice.recent.map((item) => item.percent)

  const savedResume = Boolean(data.profile.checks.find((check) => check.label === 'Master résumé saved')?.pass)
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
    {
      label: 'Résumé',
      done: savedResume,
      title: 'Add your résumé',
      detail: 'Upload your résumé or paste your experience to build your profile.',
      action: 'Open résumé',
      run: () => go('Profile'),
    },
    {
      label: 'Target',
      done: Boolean(target),
      title: 'Choose a role to prepare for',
      detail: 'Compare your experience with a company notice or a role template.',
      action: 'Choose target',
      run: () => go('Prepare'),
    },
    {
      label: 'Generate roadmap',
      done: Boolean(planId),
      title: 'Build your study plan',
      detail: target ? `Use the skill gaps in ${target.title} to plan your next study sessions.` : 'Generate a study plan from your target.',
      action: 'Open roadmap',
      run: openRoadmap,
    },
    {
      label: 'Submit practice test',
      done: data.practice.attempts > 0,
      title: 'Take your first timed test',
      detail: 'Set a baseline. Your results show which topics need another session.',
      action: 'Configure test',
      run: () => go('Practice'),
    },
    {
      label: 'Applications',
      done: data.applications.total > 0,
      title: 'Track your first opportunity',
      detail: 'Record a role you found or choose one from matched jobs.',
      action: 'Open tracker',
      run: () => go('Tracker'),
    },
  ]
  const next = steps.find((step) => !step.done)

  return (
    <div className="stack">
      <header className="page-head">
        <div>
          <p className="eyebrow">MY WORKSPACE</p>
          <h1>Preparation overview</h1>
        </div>
        {target && (
          <button className="quiet" onClick={() => openAnalysis(target.id)}>
            Active target: {target.title}
          </button>
        )}
      </header>

      <Panel className="hero journey-hero">
        <div className="hero-grid">
          <div className="hero-copy">
            <p className="hero-kicker">{next ? 'Your next step' : 'Continue preparing'}</p>
            <h2 className="hero-title">{next?.title ?? 'Review your progress'}</h2>
            <p className="lede">{next?.detail ?? 'Revisit your study plan and update the skills you have practised.'}</p>
            <div className="button-row">
              <button onClick={next?.run ?? steps[2].run}>
                {next?.action ?? 'Open roadmap'} <ArrowRight size={15} aria-hidden="true" />
              </button>
              {next && next !== steps[2] && target && (
                <button className="quiet" onClick={openRoadmap}>
                  Open roadmap
                </button>
              )}
            </div>
          </div>
          <div className="hero-viz">
            <Radar parts={data.readiness.parts} score={data.readiness.score} />
            <p className="hero-viz-cap">Overall preparation across six signals</p>
            <p className="sr-only">
              {data.readiness.parts.map((part) => `${part.label}: ${Math.round(part.score)}% (${part.weight}% weight)`).join('. ')}
            </p>
          </div>
        </div>
        <ol className="journey-strip" aria-label="Preparation milestones">
          {steps.map((step) => (
            <li key={step.label} className={step.done ? 'done' : step === next ? 'current' : ''}>
              <span aria-hidden="true">
                {step.done ? <Check size={13} strokeWidth={2.4} /> : <Circle size={12} />}
              </span>
              {step.label}
              <span className="sr-only">{step.done ? ' complete' : ' pending'}</span>
            </li>
          ))}
        </ol>
      </Panel>

      <div className="grid-4">
        <article className="metric">
          <div className="metric-icon" aria-hidden="true"><Timer size={15} /></div>
          <small>Best mock test</small>
          <strong>{data.practice.attempts ? <><CountUp value={data.practice.best} />%</> : '—'}</strong>
          <span>{data.practice.attempts} attempt(s) submitted</span>
        </article>
        <article className="metric">
          <div className="metric-icon" aria-hidden="true"><MapIcon size={15} /></div>
          <small>Roadmap</small>
          <strong><CountUp value={data.roadmap.progress.percent} />%</strong>
          <span>{!planId ? 'No roadmap generated' : data.roadmap.progress.total > 0 && data.roadmap.progress.done === data.roadmap.progress.total ? 'Roadmap complete' : 'Roadmap generated'} · {data.roadmap.progress.done}/{data.roadmap.progress.total} steps done</span>
        </article>
        <article className="metric">
          <div className="metric-icon" aria-hidden="true"><Briefcase size={15} /></div>
          <small>Applications</small>
          <strong><CountUp value={data.applications.total} /></strong>
          <span>{data.applications.counts.interview ?? 0} in interview · {data.applications.counts.offer ?? 0} offer</span>
        </article>
        <article className="metric">
          <div className="metric-icon" aria-hidden="true"><Mic size={15} /></div>
          <small>Mock interviews</small>
          <strong><CountUp value={data.interview.completed} /></strong>
          <span>{data.interview.planned} planned</span>
        </article>
      </div>

      <details className="signals-disclosure" open>
        <summary>Readiness signals breakdown (6 weighted dimensions)</summary>
        <div className="readiness-grid">
          {data.readiness.parts.map((part) => (
            <article className="readiness-card" key={part.label}>
              <div className="readiness-card-head">
                <span className="readiness-icon" aria-hidden="true">{ICONS[part.label] ?? <Target size={15} />}</span>
                <small>{part.label}</small>
                <span className="weight">{part.weight}% wt</span>
              </div>
              <strong><CountUp value={part.score} /></strong>
              <Bar value={part.score} />
            </article>
          ))}
        </div>
      </details>

      <div className="grid-2">
        <Panel
          title="Next up"
          eyebrow="YOUR SCHEDULE"
          actions={<button className="quiet" onClick={() => go('Tracker')}>Open tracker</button>}
        >
          {data.applications.overdue > 0 && (
            <p className="notice-row">
              {data.applications.overdue} {data.applications.overdue === 1 ? 'item is' : 'items are'} overdue. Update the tracker.
            </p>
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
          eyebrow={data.roadmap.role_name ? data.roadmap.role_name.toUpperCase() : 'STUDY PLAN'}
          actions={
            <button className="quiet" disabled={!planId && !target} onClick={openRoadmap}>
              Open roadmap
            </button>
          }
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
            <Empty
              title={data.practice.attempts ? 'One attempt so far' : 'No baseline yet'}
              action={<button onClick={() => go('Practice')}>Start a timed test</button>}
            >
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
                  <span aria-hidden="true">{check.pass ? <Check size={14} /> : <Circle size={13} />}</span>
                  {check.label}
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
                    <small>
                      Keyword match {item.keyword_score == null ? 'unavailable' : item.keyword_score + '%'} · technical readiness {item.technical_readiness == null ? 'unavailable' : item.technical_readiness + '%'} · target ATS {item.ats_score == null ? 'unavailable' : item.ats_score + '%'}
                    </small>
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

      <Panel
        title="Placement assistant"
        eyebrow="GROUNDED GUIDANCE"
        actions={<span className="pill">{askReply ? (askReply.provider === 'llm' ? 'AI-assisted' : 'Rules-backed') : 'Ready'}</span>}
      >
        <div className="stack-sm">
          <div className="tag-row">
            {[
              'What should I study today?',
              'Which role suits me best?',
              'Why is my readiness score low?',
              'Which upcoming deadlines should I prioritize?',
              'What should I practice before my interview?',
            ].map((q) => (
              <button
                key={q}
                type="button"
                className="quiet"
                disabled={askBusy}
                onClick={() => { setAskText(q); void askAssistant(q) }}
              >
                {q}
              </button>
            ))}
          </div>
          <form
            className="jobs-filters-row"
            onSubmit={(e) => { e.preventDefault(); void askAssistant(askText) }}
          >
            <input
              value={askText}
              onChange={(e) => setAskText(e.target.value)}
              placeholder="Ask about your readiness, deadlines, projects, or study plan…"
              aria-label="Ask placement assistant"
            />
            <button type="submit" disabled={askBusy || askText.trim().length < 2}>
              {askBusy ? 'Thinking…' : 'Ask'}
            </button>
          </form>
          {askError && <ErrorNote error={askError} />}
          {askReply && (
            <div className="stack-sm">
              <p>{askReply.answer}</p>
              <div className="tag-row">
                <small className="muted">Sources: {askReply.sources.join(', ')}</small>
                {askReply.links.map((lk) => (
                  <button key={lk.page} type="button" className="quiet" onClick={() => go(lk.page)}>
                    {lk.label} →
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      </Panel>
    </div>
  )
}
