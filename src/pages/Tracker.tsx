import { useEffect, useState } from 'react'
import type { Application, Tracker } from '../api'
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
  onDragEnd,
}: {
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
      <div className="card-actions">
        {item.apply_url && <a href={item.apply_url} target="_blank" rel="noreferrer">Career page ↗</a>}
        <button className="link danger" disabled={busy} onClick={() => void onDelete(item)}>Remove</button>
      </div>
    </article>
  )
}

export default function TrackerPage({ go, onChanged }: { go: (page: string) => void; onChanged: () => void }) {
  const [data, setData] = useState<Tracker | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [note, setNote] = useState('')
  const [adding, setAdding] = useState(false)
  const [dragId, setDragId] = useState<string | null>(null)
  const [over, setOver] = useState<string | null>(null)

  async function load() {
    const value = await api<Tracker>('tracker')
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

  const total = data.items.length

  return (
    <div className="stack">
      <header className="page-head">
        <div>
          <p className="eyebrow">APPLICATIONS</p>
          <h1>Application tracker</h1>
          <p className="lede">A simple pipeline from saved to offer. Drag a card between columns, or use its status menu on mobile.</p>
        </div>
        <button aria-expanded={adding} onClick={() => setAdding(!adding)}>{adding ? 'Close form' : 'Add application'}</button>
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
            <label><span>Stage</span><select name="status">{data.statuses.map(stage => <option value={stage} key={stage}>{STATUS_LABELS[stage]}</option>)}</select></label>
          </div>
          <button disabled={busy}>Save application</button>
        </form>
      </Panel>}

      <div className="grid-6">
        {data.statuses.map((status) => (
          <article className="mini" key={status}>
            <small>{STATUS_LABELS[status] ?? status}</small>
            <strong>{data.counts[status] ?? 0}</strong>
          </article>
        ))}
      </div>

      {total === 0 ? (
        <Empty title="Nothing tracked yet" action={<button onClick={() => go('Jobs')}>Browse matched jobs</button>}>
          Choose Add application for a campus notice, referral or role you found yourself. You can also save a matched job.
        </Empty>
      ) : (
        <div className="kanban">
          {data.statuses.map((status) => (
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
              <header><strong>{STATUS_LABELS[status] ?? status}</strong><span>{data.counts[status] ?? 0}</span></header>
              {data.items.filter((item) => item.status === status).map((item) => (
                <AppCard
                  key={item.id}
                  item={item}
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
