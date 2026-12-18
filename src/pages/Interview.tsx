import { useEffect, useState } from 'react'
import type { Interview, InterviewSession, Role } from '../api'
import { api, clock } from '../api'
import { Bar, Empty, ErrorNote, Loading, Panel, Tag } from '../components'

function AnswerFeedback({role, question, analysisId}: {role: string; question: string; analysisId?: string | null}) {
  const [answer, setAnswer] = useState('')
  const [feedback, setFeedback] = useState<{technical:string; relevance:string; explanation:string; provider:string; signals: string[]; suggestions: string[]; target?: {skills: string[]; reviewed: boolean}; rubric?: {mentioned: string[]; review: string[]; followup: string} | null} | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function reviewAnswer() {
    setBusy(true)
    setError('')
    try {
      setFeedback(await api('interview/feedback', 'POST', {answer, role, question, analysis_id: analysisId || null}))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Feedback unavailable.')
    } finally {
      setBusy(false)
    }
  }
  return <details>
    <summary>Practice a written answer</summary>
    <label>Your answer<textarea value={answer} maxLength={4000} disabled={busy}
      onChange={event => {setAnswer(event.target.value); setFeedback(null)}} /></label>
    <button disabled={busy || answer.trim().length < 10} onClick={() => void reviewAnswer()}>
      {busy ? 'Checking…' : 'Check answer structure'}</button>
    {error && <ErrorNote error={error} />}
    {feedback && <div aria-live="polite">
      <small>{feedback.provider === "llm" ? "AI-selected coaching priority" : "Offline coaching"} · practice feedback</small>
      <p>{feedback.technical}</p><p>{feedback.relevance}</p><p>{feedback.explanation}</p>
      <p>Answer structure detected · {feedback.signals.join(', ') || 'No signals found'}</p>
      {feedback.target?.reviewed && (
        <p className="fine-print">Reviewed target requirements used for relevance · {feedback.target.skills.join(', ')}</p>
      )}
      {feedback.rubric && <>
        <p>Reference concepts mentioned · {feedback.rubric.mentioned.join(', ') || 'None detected'}</p>
        <p>Concepts to revisit · {feedback.rubric.review.join(', ') || 'All detected'}</p>
        <p>Follow-up · {feedback.rubric.followup}</p>
        <small>Feedback uses term matching. Topics to revisit appear in the next roadmap for this role.</small>
      </>}
      {feedback.suggestions.map(hint => <p key={hint}>{hint}</p>)}
    </div>}
  </details>
}

export default function InterviewPage({
  role,
  roles,
  onRoleChange,
  onChanged,
  go,
  analysisId,
}: {
  role: Role | undefined
  roles: Role[]
  onRoleChange: (id: string) => void
  go: (page: string) => void
  onChanged: () => void
  analysisId?: string | null
}) {
  const [data, setData] = useState<Interview | null>(null)
  const [error, setError] = useState('')
  const [note, setNote] = useState('')
  const [busy, setBusy] = useState(false)
  const [scheduled, setScheduled] = useState('')
  const [interviewer, setInterviewer] = useState('')
  const [checked, setChecked] = useState<Record<string, boolean>>({})
  const [qTab, setQTab] = useState<'behavioural' | 'technical' | 'resume'>('behavioural')
  const [drill, setDrill] = useState(0)
  const [left, setLeft] = useState(60)
  const [running, setRunning] = useState(false)

  function load(roleId: string) {
    return api<Interview>(`interview?role=${roleId}`).then(setData)
  }

  useEffect(() => {
    if (!role) return
    setData(null)
    load(role.id).catch((err: Error) => setError(err.message))
  }, [role?.id])

  useEffect(() => {
    if (!running) return
    const timer = window.setInterval(() => {
      setLeft((value) => {
        if (value <= 1) {
          setRunning(false)
          return 0
        }
        return value - 1
      })
    }, 1000)
    return () => window.clearInterval(timer)
  }, [running])

  async function act(task: () => Promise<void>) {
    if (busy) return
    setBusy(true)
    setError('')
    setNote('')
    try {
      await task()
      if (role) await load(role.id)
      onChanged()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Request failed.')
    } finally {
      setBusy(false)
    }
  }

  function addSession() {
    if (!role) return
    return act(async () => {
      await api('interview/sessions', 'POST', {
        role: role.id,
        scheduled: scheduled || null,
        interviewer,
      })
      setScheduled('')
      setInterviewer('')
      setNote('Mock interview planned. Add the feedback after the session.')
    })
  }

  function updateSession(session: InterviewSession, status: string, rating?: number) {
    return act(async () => {
      await api(`interview/sessions/${session.id}`, 'PATCH', { status, rating })
      setNote(status === 'completed' ? 'Session marked completed.' : 'Session updated.')
    })
  }

  function nextDrill() {
    const total = data?.prep_questions.length ?? 1
    setDrill((drill + 1) % total)
    setLeft(60)
    setRunning(false)
  }

  if (!role) return <Loading label="Choose a role first…" />
  if (error && !data) return <ErrorNote error={error} />
  if (!data) return <Loading label="Preparing interview pack…" />

  const question = data.prep_questions[drill % Math.max(1, data.prep_questions.length)]

  return (
    <div className="stack">
      <header className="page-head">
        <div>
          <p className="eyebrow">LIVE PRACTICE</p>
          <h1>Interview with a human</h1>
          <p className="lede">Prepare with the checklist, rehearse out loud, then book a demo interview on the partner platform before the real thing.</p>
        </div>
        <label className="inline-select">
          <span>Role</span>
          <select value={role.id} onChange={(event) => onRoleChange(event.target.value)}>
            {roles.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
          </select>
        </label>
      </header>

      <ErrorNote error={error} />
      {(note || busy) && <p className="status">{busy ? 'Working…' : note}</p>}

      <Panel className="platform">
        <div className="platform-grid">
          <div>
            <p className="eyebrow">PARTNER PLATFORM</p>
            <h2>incruit.online</h2>
            <p className="muted">{data.platform_note || 'Book a live demo interview with a real interviewer on incruit.online.'}</p>
            <div className="button-row">
              <a className="button" href={data.platform} target="_blank" rel="noreferrer">Open incruit.online ↗</a>
            </div>
          </div>
          <img className="platform-art" src="/illustrations/interview.svg" alt="" aria-hidden="true" />
        </div>
      </Panel>

      <div className="grid-2">
        <Panel title="Your prep pack" eyebrow={data.role_name}>
          <h4>Topics they will probe</h4>
          <div className="tag-row">{data.topics.map((topic) => <Tag key={topic} tone="info">{topic}</Tag>)}</div>
          {data.gaps.length > 0 && (
            <>
              <h4>Be ready to discuss gaps</h4>
              <div className="tag-row">{data.gaps.map((gap) => <Tag key={gap} tone="low">{gap}</Tag>)}</div>
            </>
          )}
          <p className="fine-print">Name the gap, say what you are doing about it, and show the nearest proof you have.</p>
        </Panel>

        <Panel title="Pre-interview checklist" eyebrow="DO THESE">
          <div className="check-list">
            {data.checklist.map((item) => (
              <label key={item} className="check-row">
                <input
                  type="checkbox"
                  checked={Boolean(checked[item])}
                  onChange={(event) => setChecked({ ...checked, [item]: event.target.checked })}
                />
                <span>{item}</span>
              </label>
            ))}
          </div>
        </Panel>
      </div>

      <Panel
        title="60-second drill"
        eyebrow="SPEAK IT OUT LOUD"
        actions={<Tag tone={running ? 'good' : left === 0 ? 'mid' : 'info'}>{running ? 'Running' : left === 0 ? 'Time' : 'Ready'}</Tag>}
      >
        <p className="drill-question">{question}</p>
        <AnswerFeedback key={role.id + (analysisId ?? '') + question} role={role.id} question={question} analysisId={analysisId} />
        <div className="drill-row">
          <div className={`timer ${left <= 10 ? 'low' : ''}`}>
            <small>Time left</small>
            <strong>{clock(left)}</strong>
          </div>
          <div className="button-row" style={{ marginTop: 0 }}>
            <button disabled={left === 0} onClick={() => setRunning(!running)}>{running ? 'Pause' : 'Start drill'}</button>
            <button className="quiet" onClick={nextDrill}>Next question</button>
            <button className="quiet" onClick={() => { setLeft(60); setRunning(false) }}>Reset</button>
          </div>
        </div>
        <div style={{ marginTop: '.8rem' }}>
          <Bar value={((60 - left) / 60) * 100} label="Answer window" />
        </div>
        <p className="fine-print">Answer aloud: situation, action, result. If you run out of time, restart and tighten the story.</p>
      </Panel>

      <Panel title="Question bank" eyebrow="BEHAVIOURAL · TECHNICAL · RÉSUMÉ">
        <p className="fine-print">
          Résumé questions use only projects and skills found in your reviewed résumé.
          {' '}{data.ai.note}
          {' '}{data.ai.used ? 'The optional provider re-ranked this local list.' : 'Deterministic order is in use.'}
        </p>
        <div className="tabs" role="tablist" aria-label="Question categories">
          <button type="button" role="tab" aria-selected={qTab === 'behavioural'} className={qTab === 'behavioural' ? 'active' : 'quiet'} onClick={() => setQTab('behavioural')}>
            Behavioural ({data.behavioural.length})
          </button>
          <button type="button" role="tab" aria-selected={qTab === 'technical'} className={qTab === 'technical' ? 'active' : 'quiet'} onClick={() => setQTab('technical')}>
            Technical ({data.role_specific.length})
          </button>
          <button type="button" role="tab" aria-selected={qTab === 'resume'} className={qTab === 'resume' ? 'active' : 'quiet'} onClick={() => setQTab('resume')}>
            From your résumé ({data.resume_based.length})
          </button>
        </div>
        {qTab === 'behavioural' && (
          <ol className="questions">
            {data.behavioural.map((item) => (
              <li key={item.question}>
                {item.question}
                {item.guidance && <small className="fine-print"> · {item.guidance}</small>}
              </li>
            ))}
          </ol>
        )}
        {qTab === 'technical' && (
          <ol className="questions">
            {data.role_specific.map((item) => (
              <li key={item.question}>
                {item.question}{' '}
                {item.skill && <Tag tone="info">{item.skill}</Tag>}
                {item.followup && <small className="fine-print"> · Follow-up: {item.followup}</small>}
              </li>
            ))}
          </ol>
        )}
        {qTab === 'resume' && (
          data.resume_based.length > 0 ? (
            <ol className="questions">
              {data.resume_based.map((item) => (
                <li key={item.question}>
                  {item.question}{' '}
                  {item.project && <Tag>{item.project}</Tag>}
                  {item.kind === 'gap' && <Tag tone="low">gap</Tag>}
                </li>
              ))}
            </ol>
          ) : (
            <p className="muted">Save your résumé in Prepare to generate project-specific interview questions.</p>
          )
        )}
      </Panel>

      <Panel title="Your mock interviews" eyebrow="SCHEDULE & FEEDBACK">
        <div className="form-grid form-grid-end">
          <label><span>Date</span><input type="date" value={scheduled} onChange={(event) => setScheduled(event.target.value)} /></label>
          <label><span>Interviewer (optional)</span><input value={interviewer} onChange={(event) => setInterviewer(event.target.value)} placeholder="Name or platform" /></label>
          <button disabled={busy} onClick={() => void addSession()}>Add planned session</button>
        </div>

        {data.sessions.length === 0 ? (
          <Empty title="No mock interviews yet">Book one on incruit.online, then log it here to track feedback.</Empty>
        ) : (
          <div className="stack-sm">
            {data.sessions.map((session) => (
              <article className="session" key={session.id}>
                <div>
                  <strong>{session.role} mock</strong>
                  <small>{session.scheduled ? (/^\d{4}-\d{2}-\d{2}$/.test(session.scheduled) ? session.scheduled : new Date(session.scheduled).toLocaleDateString()) : 'Date not set'} {session.interviewer ? `· ${session.interviewer}` : ''}</small>
                  {session.notes && <p className="muted">{session.notes}</p>}
                </div>
                <div className="session-actions">
                  <Tag tone={session.status === 'completed' ? 'good' : session.status === 'cancelled' ? 'low' : 'info'}>{session.status}</Tag>
                  {session.rating && <Tag tone="mid">{session.rating}/5</Tag>}
                  {session.status === 'planned' && (
                    <>
                      <button className="quiet" disabled={busy} onClick={() => void updateSession(session, 'completed')}>Mark completed</button>
                      <button className="quiet" disabled={busy} onClick={() => void updateSession(session, 'cancelled')}>Cancel</button>
                    </>
                  )}
                </div>
              </article>
            ))}
          </div>
        )}
      </Panel>
      <div className="button-row"><button onClick={() => go('Jobs')}>Continue to matched jobs →</button></div>
    </div>
  )
}
