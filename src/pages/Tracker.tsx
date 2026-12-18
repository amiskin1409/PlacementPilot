import { useEffect, useState } from 'react'
import type { Application, Tracker, ApprovedExport } from '../api'
import { api, STATUS_LABELS } from '../api'
import { Empty, ErrorNote, Loading, Panel } from '../components'

function AppCard({
  item,
  statuses,
  busy,
  dragging,
  onStatus,
  onNotes,
  onDelete,
  onDragStart,
  onDragEnd, exports, onEdit, prepare,
}: {
  exports: ApprovedExport[]
  prepare: (id:string) => void
  onEdit: (fields: FormData) => Promise<void>
  item: Application
  statuses: string[]
  busy: boolean
  dragging: boolean
  onStatus: (item: Application, status: string) => Promise<void>
  onNotes: (item: Application, notes: string) => Promise<void>
  onDelete: (item: Application) => Promise<void>
  onDragStart: (item: Application) => void
  onDragEnd: () => void
}) {
  const [notes, setNotes] = useState(item.notes)
  useEffect(() => setNotes(item.notes), [item.notes])
  return (
    <article className={`app-card ${dragging ? 'dragging' : ''}`}>
      <div className="app-card-top">
        <strong>{item.role}</strong>
        <span
          className="drag-handle"
          draggable={!busy}
          role="button"
          tabIndex={0}
          title="Drag to another column"
          aria-label={`Drag ${item.company} to another column`}
          onDragStart={(event) => {
            event.dataTransfer.effectAllowed = 'move'
            event.dataTransfer.setData('text/plain', item.id)
            onDragStart(item)
          }}
          onDragEnd={onDragEnd}
        >⠿</span>
      </div>
      <small>{item.company} · {item.location ?? 'Location not set'}</small>
      <select value={item.status} disabled={busy} aria-label={`Status for ${item.company}`} onChange={(event) => void onStatus(item, event.target.value)}>
        {statuses.map((status) => <option key={status} value={status}>{STATUS_LABELS[status] ?? status}</option>)}
      </select>
      <details>
        <summary>Notes</summary>
        <textarea rows={3} value={notes} onChange={(event) => setNotes(event.target.value)} placeholder="Recruiter, deadline, next round…" />
        <button className="quiet" disabled={busy} onClick={() => void onNotes(item, notes)}>Save note</button>
      </details>
      <details><summary>Schedule and résumé</summary>
        <form onSubmit={e => { e.preventDefault(); void onEdit(new FormData(e.currentTarget)) }}>
          <label>Company<input name="company" required defaultValue={item.company} maxLength={160}/></label>
          <label>Role<input name="role" required defaultValue={item.role} maxLength={160}/></label>
          <label>Application deadline<input type="date" name="deadline" defaultValue={item.deadline || ''}/></label>
          <label>Interview date<input type="date" name="interview_date" defaultValue={item.interview_date || ''}/></label>
          <label>Assessment date<input type="date" name="assessment_date" defaultValue={item.assessment_date || ''}/></label>
          <label>Approved résumé<select name="export_id" defaultValue={item.export_id || ''}><option value="">None selected</option>
            {exports.map(e => <option key={e.id} value={e.id}>{e.title} · revision {e.revision} · {e.template} · {e.id.slice(0,6)}</option>)}</select></label>
          <button disabled={busy}>Save application details</button>
        </form>
        {item.export_id && <a href={`/api/approved-exports/${item.export_id}/pdf`}>Download associated résumé</a>}
        {exports.filter(e => e.id === item.export_id).map(e => <button key={e.id} onClick={() => prepare(e.analysis)}>Open target preparation</button>)}
        <h4>Stage history</h4>{item.history.map((event, i) => <p key={i}>{STATUS_LABELS[event.status] || event.status} · {new Date(event.created * 1000).toLocaleDateString()}</p>)}
      </details>
      <div className="card-actions">
        {item.apply_url && <a href={item.apply_url} target="_blank" rel="noreferrer">Career page ↗</a>}
        <button className="link danger" disabled={busy} onClick={() => void onDelete(item)}>Remove</button>
      </div>
    </article>
  )
}

function downloadIcs(items: Application[]) {
  const events: string[] = []
  for (const app of items) {
    for (const [field, label] of [
      ['interview_date', 'Interview'],
      ['assessment_date', 'Online Assessment'],
      ['deadline', 'Application Deadline'],
    ] as const) {
      const val = app[field]
      if (!val) continue
      const ymd = val.replaceAll('-', '')
      if (!/^\d{8}$/.test(ymd)) continue
      events.push(
        'BEGIN:VEVENT',
        `UID:${app.id}-${field}@placementpilot.local`,
        `DTSTART;VALUE=DATE:${ymd}`,
        `SUMMARY:${app.company} - ${app.role} (${label})`,
        `DESCRIPTION:Status: ${app.status}${app.notes ? ` | ${app.notes.replace(/\r?\n/g, ' ')}` : ''}`,
        'END:VEVENT',
      )
    }
  }
  if (!events.length) return false
  const ics = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//PlacementPilot//Schedule//EN', ...events, 'END:VCALENDAR'].join('\r\n')
  const blob = new Blob([ics], { type: 'text/calendar;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = 'placement-schedule.ics'
  a.click()
  URL.revokeObjectURL(url)
  return true
}

export default function TrackerPage({ go, onChanged, prepare }: { prepare: (id:string) => void; go: (page: string) => void; onChanged: () => void }) {
  const [data, setData] = useState<Tracker | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [note, setNote] = useState('')
  const [exports, setExports] = useState<ApprovedExport[]>([])
  const [company, setCompany] = useState('')
  const [stage, setStage] = useState('')
  const [adding, setAdding] = useState(false)
  const [dragId, setDragId] = useState<string | null>(null)
  const [over, setOver] = useState<string | null>(null)

  async function load() {
    const [value, versions] = await Promise.all([api<Tracker>('tracker'), api<ApprovedExport[]>('approved-exports')])
    setExports(versions)
    setData(value)
  }

  useEffect(() => {
    load().catch((err: Error) => setError(err.message))
  }, [])

  async function act(task: () => Promise<void>) {
    if (busy) return
    setBusy(true)
    setError('')
    setNote('')
    try {
      await task()
      await load()
      onChanged()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Request failed.')
    } finally {
      setBusy(false)
    }
  }

  async function moveTo(item: Application, status: string) {
    if (item.status === status) return
    await act(async () => {
      await api(`tracker/${item.id}`, 'PATCH', { status })
      setNote(`${item.company} moved to ${STATUS_LABELS[status] ?? status}.`)
    })
  }

  function drop(status: string) {
    const item = data?.items.find((value) => value.id === dragId)
    setDragId(null)
    setOver(null)
    if (item) void moveTo(item, status)
  }

  if (error && !data) return <ErrorNote error={error} />
  if (!data) return <Loading label="Opening tracker…" />

  const items = data.items.filter(i => i.company.toLowerCase().includes(company.toLowerCase()) && (!stage || stage === i.status))
  const visibleStages = data.statuses.filter(s => !stage || stage === s)
  const total = data.items.length

  return (
    <div className="stack">
      <header className="page-head">
        <div>
          <p className="eyebrow">APPLICATIONS</p>
          <h1>Application tracker</h1>
          <p className="lede">A simple pipeline from saved to offer. Drag a card between columns, or use its status menu on mobile.</p>
        </div>
        <div className="tag-row">
          <button
            type="button"
            className="quiet"
            onClick={() => {
              if (!downloadIcs(data.items)) setNote('Add a deadline, assessment, or interview date to export an .ics calendar.')
              else setNote('Exported placement-schedule.ics.')
            }}
          >
            Export .ics
          </button>
          <button aria-expanded={adding} onClick={() => setAdding(!adding)}>{adding ? 'Close form' : 'Add application'}</button>
        </div>
      </header>

      <ErrorNote error={error} />
      {(note || busy) && <p className="status">{busy ? 'Updating…' : note}</p>}

      {adding && <Panel title="Add an opportunity">
        <form onSubmit={event => {
          event.preventDefault()
          const fields = new FormData(event.currentTarget)
          void act(async () => {
            await api('tracker/personal', 'POST', { company: fields.get('company'), role: fields.get('role'), status: fields.get('status'), apply_url: fields.get('url') || null })
            setAdding(false)
            setNote('Application added.')
          })
        }}>
          <div className="form-grid">
            <label><span>Company</span><input name="company" required maxLength={160} pattern=".*\S.*" /></label>
            <label><span>Job title</span><input name="role" required maxLength={160} pattern=".*\S.*" /></label>
            <label><span>Job link (optional)</span><input name="url" type="url" pattern="https?://.+" placeholder="https://" /></label>
            <label><span>Stage</span><select name="status">{data.statuses.map(stage => <option value={stage} key={stage}>{STATUS_LABELS[stage] || stage}</option>)}</select></label>
          </div>
          <button disabled={busy}>Save application</button>
        </form>
      </Panel>}

      <div className="form-grid"><label>Filter company<input value={company} onChange={e => setCompany(e.target.value)}/></label>
        <label>Filter stage<select value={stage} onChange={e => setStage(e.target.value)}><option value="">All stages</option>{data.statuses.map(s => <option key={s} value={s}>{STATUS_LABELS[s] || s}</option>)}</select></label></div>
      {total > 0 && !items.length && <p>No matching applications.</p>}
      <div className="grid-6">
        {visibleStages.map((status) => (
          <article className="mini" key={status}>
            <small>{STATUS_LABELS[status] ?? status}</small>
            <strong>{items.filter(i => i.status === status).length}</strong>
          </article>
        ))}
      </div>

      {total === 0 ? (
        <Empty title="Nothing tracked yet" action={<button onClick={() => go('Jobs')}>Browse matched jobs</button>}>
          Choose Add application for a campus notice, referral or role you found yourself. You can also save a matched job.
        </Empty>
      ) : (
        <div className="kanban">
          {visibleStages.map((status) => (
            <div
              className={`kanban-column ${over === status ? 'drop-target' : ''}`}
              key={status}
              onDragOver={(event) => {
                event.preventDefault()
                event.dataTransfer.dropEffect = 'move'
                if (over !== status) setOver(status)
              }}
              onDragLeave={(event) => {
                if (!event.currentTarget.contains(event.relatedTarget as Node)) setOver(null)
              }}
              onDrop={(event) => {
                event.preventDefault()
                drop(status)
              }}
            >
              <header><strong>{STATUS_LABELS[status] ?? status}</strong><span>{items.filter(i => i.status === status).length}</span></header>
              {items.filter((item) => item.status === status).map((item) => (
                <AppCard
                  key={item.id}
                  item={item} exports={exports} prepare={prepare}
                  onEdit={fields => act(async () => { await api(`tracker/${item.id}`, 'PATCH', Object.fromEntries(['company','role','deadline','interview_date','assessment_date','export_id'].map(key => [key, fields.get(key)]))); setNote('Application details saved.') })}
                  statuses={data.statuses}
                  busy={busy}
                  dragging={dragId === item.id}
                  onStatus={(target, next) => moveTo(target, next)}
                  onNotes={(target, notes) => act(async () => {
                    await api(`tracker/${target.id}`, 'PATCH', { notes })
                    setNote('Note saved.')
                  })}
                  onDelete={(target) => act(async () => {
                    if (!window.confirm(`Remove ${target.company} from the tracker?`)) return
                    await api(`tracker/${target.id}`, 'DELETE')
                    setNote('Application removed.')
                  })}
                  onDragStart={(target) => setDragId(target.id)}
                  onDragEnd={() => { setDragId(null); setOver(null) }}
                />
              ))}
              {data.counts[status] === 0 && <p className="column-empty">Drop a card here</p>}
            </div>
          ))}
        </div>
      )}


    </div>
  )
}
