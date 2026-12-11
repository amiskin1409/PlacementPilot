import QuestionLibrary from './QuestionLibrary'
import { useEffect, useMemo, useRef, useState, type TouchEvent } from 'react'
import type { Attempt, AttemptResult, AttemptSummary, Role, Question } from '../api'
import { api, clock } from '../api'
import { Bar, Confetti, Empty, ErrorNote, Loading, Panel, Ring, Tag } from '../components'

type Meta = {
  sections: string[]
  counts: Record<string, number>
  unseen?: Record<string, number>
  attempts: AttemptSummary[]
}

const STORE = 'pp_attempt'
const STORE_ANSWERS = 'pp_answers'

const JUDGES = [
  { name: 'LeetCode', note: 'Topic-wise problems and contests', url: 'https://leetcode.com/problemset/' },
  { name: 'HackerRank', note: 'Company-style coding challenges', url: 'https://www.hackerrank.com/domains/algorithms' },
  { name: 'GeeksforGeeks', note: 'Practice tracks with explanations', url: 'https://www.geeksforgeeks.org/explore' },
]

function questionBody(question: Question) {
  if (question.question.includes('\n')) {
    const [lead, ...code] = question.question.split('\n')
    return (
      <>
        <p>{lead}</p>
        <pre className="code">{code.join('\n')}</pre>
      </>
    )
  }
  return <p>{question.question}</p>
}

export default function PracticePage({ roleId, onFinished, go }: { roleId: string; onFinished: () => void; go: (page: string) => void }) {
  const [view, setView] = useState<'Timed tests' | 'Coding practice' | 'Interview FAQs'>('Timed tests')
  const [meta, setMeta] = useState<Meta | null>(null)
  const [error, setError] = useState('')
  const [note, setNote] = useState('')
  const [busy, setBusy] = useState(false)
  const [sections, setSections] = useState<string[]>(['aptitude', 'core', 'technical', 'debugging', 'coding'])
  const [perSection, setPerSection] = useState(5)
  const [duration, setDuration] = useState(20)
  const [active, setActive] = useState<Attempt | null>(null)
  const [answers, setAnswers] = useState<Record<string, number>>({})
  const [index, setIndex] = useState(0)
  const [remaining, setRemaining] = useState(0)
  const [result, setResult] = useState<AttemptResult | null>(null)
  const [reviewMode, setReviewMode] = useState(false)
  const answersRef = useRef<Record<string, number>>({})
  const submittedRef = useRef(false)
  const swipe = useRef<{ x: number; y: number } | null>(null)

  function refreshMeta() {
    return api<Meta>(`practice/meta?role=${roleId}`).then(setMeta)
  }

  useEffect(() => {
    refreshMeta().catch((err: Error) => setError(err.message))
    const stored = localStorage.getItem(STORE)
    if (stored) {
      api<Attempt & { remaining?: number }>(`practice/attempts/${stored}`)
        .then((attempt) => {
          if (attempt.status === 'submitted') {
            setResult(attempt as unknown as AttemptResult)
            localStorage.removeItem(STORE)
            localStorage.removeItem(STORE_ANSWERS)
          } else {
            const saved = localStorage.getItem(STORE_ANSWERS)
            if (saved) setAnswers(JSON.parse(saved) as Record<string, number>)
            setActive(attempt)
            setRemaining(Math.max(0, attempt.deadline - Math.floor(Date.now() / 1000)))
          }
        })
        .catch(() => {
          localStorage.removeItem(STORE)
          localStorage.removeItem(STORE_ANSWERS)
        })
    }
  }, [roleId])

  useEffect(() => {
    answersRef.current = answers
  }, [answers])

  useEffect(() => {
    if (!active || result) return
    const tick = () => {
      const left = Math.max(0, active.deadline - Math.floor(Date.now() / 1000))
      setRemaining(left)
      if (left === 0 && !submittedRef.current) {
        submittedRef.current = true
        void submit(true)
      }
    }
    tick()
    const timer = window.setInterval(tick, 1000)
    return () => window.clearInterval(timer)
  }, [active, result])

  useEffect(() => {
    if (!active || result) return
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'ArrowRight') setIndex((value) => Math.min(active.questions.length - 1, value + 1))
      if (event.key === 'ArrowLeft') setIndex((value) => Math.max(0, value - 1))
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [active, result])

  function touchStart(event: TouchEvent<HTMLDivElement>) {
    const touch = event.touches[0]
    if (touch) swipe.current = { x: touch.clientX, y: touch.clientY }
  }

  function touchEnd(event: TouchEvent<HTMLDivElement>) {
    const start = swipe.current
    swipe.current = null
    const touch = event.changedTouches[0]
    if (!start || !touch || !active) return
    const dx = touch.clientX - start.x
    const dy = touch.clientY - start.y
    if (Math.abs(dx) < 55 || Math.abs(dy) > 70) return
    if (dx < 0) setIndex((value) => Math.min(active.questions.length - 1, value + 1))
    if (dx > 0) setIndex((value) => Math.max(0, value - 1))
  }

  async function start() {
    if (busy) return
    setBusy(true)
    setError('')
    setNote('')
    setResult(null)
    setReviewMode(false)
    try {
      const attempt = await api<Attempt>('practice/attempts', 'POST', {
        role: roleId,
        sections,
        per_section: perSection,
        duration_min: duration,
      })
      submittedRef.current = false
      setActive(attempt)
      setAnswers({})
      setIndex(0)
      setRemaining(attempt.deadline - Math.floor(Date.now() / 1000))
      localStorage.setItem(STORE, attempt.id)
      localStorage.removeItem(STORE_ANSWERS)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not start the test.')
    } finally {
      setBusy(false)
    }
  }

  async function submit(auto = false) {
    if (!active) return
    setBusy(true)
    setError('')
    try {
      const finished = await api<AttemptResult>(`practice/attempts/${active.id}/submit`, 'POST', { answers: answersRef.current })
      setResult(finished)
      setActive(null)
      localStorage.removeItem(STORE)
      localStorage.removeItem(STORE_ANSWERS)
      setNote(auto ? 'Time ended. Your answers were submitted automatically.' : 'Test submitted.')
      await refreshMeta()
      onFinished()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not submit the test.')
      submittedRef.current = false
    } finally {
      setBusy(false)
    }
  }

  async function openHistory(attempt: AttemptSummary) {
    setBusy(true)
    setError('')
    try {
      const value = await api<Attempt & { remaining?: number }>(`practice/attempts/${attempt.id}`)
      if (value.status === 'submitted') {
        setResult(value as unknown as AttemptResult)
        setActive(null)
      } else {
        setResult(null)
        submittedRef.current = false
        if (localStorage.getItem(STORE) !== value.id) {
          setAnswers({})
          localStorage.removeItem(STORE_ANSWERS)
        }
        setActive(value)
        setRemaining(Math.max(0, value.deadline - Math.floor(Date.now() / 1000)))
        setIndex(0)
        localStorage.setItem(STORE, value.id)
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not open the attempt.')
    } finally {
      setBusy(false)
    }
  }

  function choose(questionId: string, option: number) {
    const next = { ...answers, [questionId]: option }
    setAnswers(next)
    localStorage.setItem(STORE_ANSWERS, JSON.stringify(next))
  }

  const current = active?.questions[index]
  const answered = useMemo(() => Object.keys(answers).length, [answers])

  if (error && !meta) return <ErrorNote error={error} />
  if (!meta) return <Loading label="Loading question bank…" />

  if (result) {
    return (
      <div className="stack">
        <header className="page-head">
          <div>
            <p className="eyebrow">RESULT · {result.role}</p>
            <h1>{result.percent}% in {clock(result.duration_used)}</h1>
            <p className="lede">{result.correct} correct · {result.wrong} wrong · {result.unanswered} unanswered</p>
          </div>
          <div className="button-row">
            <button onClick={() => go('Interview')}>Continue to interview prep →</button>
            <button className="quiet" onClick={() => { setResult(null); setReviewMode(false) }}>New test</button>
            <button className="quiet" onClick={() => setReviewMode(!reviewMode)}>{reviewMode ? 'Hide review' : 'Review answers'}</button>
          </div>
        </header>

        {result.late && <p className="status warn">Submitted after the deadline. In a real assessment this attempt could be void.</p>}

        <Panel className="result-hero">
          {result.percent >= 60 && <Confetti />}
          <div className="hero-grid">
            <Ring score={result.percent} size={150} caption="score" />
            <div className="stack-sm">
              {Object.entries(result.per_section).map(([section, stats]) => (
                <Bar key={section} value={stats.percent} label={`${section} · ${stats.correct}/${stats.total}`} />
              ))}
            </div>
          </div>
        </Panel>

        <Panel title="Topic breakdown" eyebrow="WHERE TO FOCUS">
          <div className="grid-2">
            {Object.entries(result.per_topic).map(([topic, stats]) => (
              <div className="topic" key={topic}>
                <div><strong>{topic}</strong><span>{stats.correct}/{stats.total}</span></div>
                <Bar value={stats.percent} />
              </div>
            ))}
          </div>
          <p className="muted">Use the topic scores to choose what to practise next.</p>
        </Panel>

        {reviewMode && (
          <Panel title="Answer review" eyebrow="LEARN FROM MISTAKES">
            <div className="stack-sm">
              {result.review.map((entry, number) => (
                <article className={`review ${entry.is_correct ? 'correct' : 'wrong'}`} key={entry.id}>
                  <div className="review-head">
                    <strong>{number + 1}. {entry.topic}</strong>
                    <Tag tone={entry.is_correct ? 'good' : 'low'}>{entry.is_correct ? 'correct' : entry.chosen === null ? 'unanswered' : 'wrong'}</Tag>
                  </div>
                  {questionBody(entry)}
                  <div className="options review-options">
                    {entry.options.map((option, optionIndex) => (
                      <div
                        key={option}
                        className={
                          optionIndex === entry.correct ? 'option correct' : optionIndex === entry.chosen ? 'option chosen' : 'option'
                        }
                      >
                        <span>{String.fromCharCode(65 + optionIndex)}</span>{option}
                      </div>
                    ))}
                  </div>
                  <p className="explanation">{entry.explanation}</p>
                </article>
              ))}
            </div>
          </Panel>
        )}

        <Panel title="Attempt history" eyebrow="PROGRESS">
          <div className="stack-sm">
            {meta.attempts.map((attempt) => (
              <button className="list-row" key={attempt.id} disabled={busy} onClick={() => void openHistory(attempt)}>
                <span><strong>{attempt.role}</strong><small>{new Date(attempt.started * 1000).toLocaleString()}</small></span>
                <span className={`pill ${attempt.percent >= 60 ? 'good' : 'mid'}`}>{attempt.status === 'active' ? 'Resume' : Math.round(attempt.percent) + '%'}</span>
              </button>
            ))}
          </div>
        </Panel>
      </div>
    )
  }

  if (active && current) {
    return (
      <div className="stack">
        <header className="page-head">
          <div>
            <p className="eyebrow">TIMED PRACTICE · {active.sections.join(' + ')}</p>
            <h1>Question {index + 1} of {active.questions.length}</h1>
          </div>
          <div className={`timer ${remaining < 60 ? 'low' : ''}`}>
            <small>Time left</small>
            <strong>{clock(remaining)}</strong>
          </div>
        </header>

        <ErrorNote error={error} />

        <div className="practice-layout">
          <Panel className="question-card" onTouchStart={touchStart} onTouchEnd={touchEnd}>
            <div className="question-progress" aria-hidden="true">
              <span style={{ width: `${((index + 1) / active.questions.length) * 100}%` }} />
            </div>
            <div className="tag-row">
              <Tag tone="info">{current.section}</Tag>
              <Tag>{current.topic}</Tag>
              <Tag>{current.difficulty}</Tag>
            </div>
            {questionBody(current)}
            <div className="options">
              {current.options.map((option, optionIndex) => (
                <label key={option} className={`option ${answers[current.id] === optionIndex ? 'selected' : ''}`}>
                  <input
                    type="radio"
                    name={current.id}
                    checked={answers[current.id] === optionIndex}
                    onChange={() => choose(current.id, optionIndex)}
                  />
                  <span>{String.fromCharCode(65 + optionIndex)}</span>{option}
                </label>
              ))}
            </div>
            <div className="button-row">
              <button className="quiet" disabled={index === 0} onClick={() => setIndex(index - 1)}>Previous</button>
              {index < active.questions.length - 1 ? (
                <button onClick={() => setIndex(index + 1)}>Next</button>
              ) : (
                <button disabled={busy} onClick={() => { if (window.confirm('Submit this test now?')) void submit() }}>Submit test</button>
              )}
            </div>
            <p className="swipe-hint">Swipe left or right to move between questions. Arrow keys work too.</p>
          </Panel>

          <aside className="practice-side">
            <Panel title="Navigator" eyebrow={`${answered}/${active.questions.length} ANSWERED`}>
              <div className="navigator">
                {active.questions.map((question, questionIndex) => (
                  <button
                    key={question.id}
                    className={`nav-dot ${questionIndex === index ? 'current' : ''} ${answers[question.id] !== undefined ? 'answered' : ''}`}
                    onClick={() => setIndex(questionIndex)}
                  >{questionIndex + 1}</button>
                ))}
              </div>
              <button className="quiet" disabled={busy} onClick={() => void submit()}>Submit now</button>
              <p className="fine-print">The timer is enforced by the server. Closing the page does not pause it.</p>
            </Panel>
          </aside>
        </div>
      </div>
    )
  }

  return (
    <div className="stack">
      <header className="page-head">
        <div>
          <p className="eyebrow">PRACTICE</p>
          <h1>Practice library</h1>
          <p className="lede">Choose a timed test, work through a coding problem or rehearse an interview answer.</p>
        </div>
      </header>

      <div className="library-switch" role="group" aria-label="Practice type">
        {(['Timed tests', 'Coding practice', 'Interview FAQs'] as const).map(name => (
          <button key={name} aria-pressed={view === name} onClick={() => setView(name)}>{name}</button>
        ))}
      </div>
      {view !== 'Timed tests' ? <QuestionLibrary kind={view} /> : <>
      <ErrorNote error={error} />
      {(note || busy) && <p className="status">{busy ? 'Working…' : note}</p>}

      <div className="grid-2">
        <Panel title="Configure your test" eyebrow="NEW ATTEMPT">
          <div className="form-grid">
            <label><span>Questions per section</span>
              <input type="number" min={1} max={20} value={perSection} onChange={(event) => setPerSection(Number(event.target.value))} />
            </label>
            <label><span>Duration (minutes)</span>
              <input type="number" min={5} max={120} value={duration} onChange={(event) => setDuration(Number(event.target.value))} />
            </label>
          </div>
          <div className="section-picker">
            {meta.sections.map((section) => {
              const available = meta.counts[section] ?? 0
              const unseen = meta.unseen?.[section] ?? available
              const checked = sections.includes(section)
              return (
                <label key={section} className={`check-pill ${checked ? 'on' : ''} ${available === 0 ? 'off' : ''}`}>
                  <input
                    type="checkbox"
                    checked={checked}
                    disabled={available === 0}
                    onChange={(event) => setSections(event.target.checked ? [...sections, section] : sections.filter((item) => item !== section))}
                  />
                  <span>{section}</span><small>{unseen} new · {available} total</small>
                </label>
              )
            })}
          </div>
          <button disabled={busy || !sections.length || !Number.isInteger(perSection) || perSection < 1 || perSection > 20 || !Number.isInteger(duration) || duration < 5 || duration > 120} onClick={() => void start()}>Start timed test</button>
          <p className="fine-print">Selected: {sections.length} section(s) × {perSection} questions ≈ {sections.reduce((total, section) => total + Math.min(perSection, meta.counts[section] ?? 0), 0)} questions.</p>
        </Panel>

        <Panel title="Your history" eyebrow="LAST ATTEMPTS">
          {meta.attempts.length === 0 ? (
            <Empty title="No attempts yet">Your first score is a baseline, not a verdict.</Empty>
          ) : (
            <div className="stack-sm">
              {meta.attempts.map((attempt) => (
                <button className="list-row" key={attempt.id} disabled={busy} onClick={() => void openHistory(attempt)}>
                  <span><strong>{attempt.role}</strong><small>{new Date(attempt.started * 1000).toLocaleString()} · {attempt.sections.join(', ')}</small></span>
                  <span className={`pill ${attempt.percent >= 60 ? 'good' : 'mid'}`}>{attempt.status === 'active' ? 'Resume' : Math.round(attempt.percent) + '%'}</span>
                </button>
              ))}
            </div>
          )}
        </Panel>
      </div>

      {sections.includes('coding') && (
        <Panel title="Run your code on an external judge" eyebrow="CODING ROUND">
          <p className="muted">
            The coding section here checks reasoning with multiple-choice questions.
            Use an external judge when you want to write and run full programs.
          </p>
          <div className="button-row">
            {JUDGES.map(judge => (
              <a className="button quiet" key={judge.name} href={judge.url} target="_blank" rel="noreferrer">
                {judge.name} · {judge.note}
              </a>
            ))}
          </div>
        </Panel>
      )}

      <Panel title="What is covered" eyebrow="QUESTION BANK">
        <div className="grid-4">
          {meta.sections.map((section) => {
            const available = meta.counts[section] ?? 0
            const unseen = meta.unseen?.[section] ?? available
            return (
              <article className="mini" key={section}>
                <small>{section}</small>
                <strong>{unseen}</strong>
                <span>unseen of {available} for this role</span>
              </article>
            )
          })}
        </div>
        <p className="fine-print">Unseen questions are served first, and a single test never repeats a question.</p>
      </Panel>
      </>}
    </div>
  )
}
