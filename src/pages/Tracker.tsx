import { useEffect, useState } from 'react'
import type { Application, Tracker } from '../api'
import { api, STATUS_LABELS } from '../api'
import { Empty, ErrorNote, Loading, Panel } from '../components'

function AppCard({
  item,
  statuses,
  busy,
  onStatus,
  onNotes,
  onDelete,
}: {
  item: Application
  statuses: string[]
  busy: boolean
  onStatus: (item: Application, status: string) => Promise<void>
  onNotes: (item: Application, notes: string) => Promise<void>
  onDelete: (item: Application) => Promise<void>
}) {
  const [notes, setNotes] = useState(item.notes)
  useEffect(() => setNotes(item.notes), [item.notes])
  return (
    <article className="app-card">
      <strong>{item.role}</strong>
      <small>{item.company} · {item.location ?? 'Location not set'}</small>
      <select value={item.status} disabled={busy} onChange={(event) => void onStatus(item, event.target.value)}>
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

  if (error && !data) return <ErrorNote error={error} />
  if (!data) return <Loading label="Opening tracker…" />

  const total = data.items.length

  return (
    <div className="stack">
      <header className="page-head">
        <div>
          <p className="eyebrow">APPLICATIONS</p>
          <h1>Track every move</h1>
          <p className="lede">A simple pipeline from saved to offer. Update it after every recruiter message.</p>
        </div>
        <button onClick={() => go('Jobs')}>Find jobs</button>
      </header>

      <ErrorNote error={error} />
      {(note || busy) && <p className="status">{busy ? 'Updating…' : note}</p>}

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
          Applying from the Jobs page adds the opening here automatically.
        </Empty>
      ) : (
        <div className="kanban">
          {data.statuses.map((status) => (
            <div className="kanban-column" key={status}>
              <header><strong>{STATUS_LABELS[status] ?? status}</strong><span>{data.counts[status] ?? 0}</span></header>
              {data.items.filter((item) => item.status === status).map((item) => (
                <AppCard
                  key={item.id}
                  item={item}
                  statuses={data.statuses}
                  busy={busy}
                  onStatus={(target, next) => act(async () => {
                    await api(`tracker/${target.id}`, 'PATCH', { status: next })
                    setNote(`${target.company} moved to ${STATUS_LABELS[next] ?? next}.`)
                  })}
                  onNotes={(target, notes) => act(async () => {
                    await api(`tracker/${target.id}`, 'PATCH', { notes })
                    setNote('Note saved.')
                  })}
                  onDelete={(target) => act(async () => {
                    if (!window.confirm(`Remove ${target.company} from the tracker?`)) return
                    await api(`tracker/${target.id}`, 'DELETE')
                    setNote('Application removed.')
                  })}
                />
              ))}
              {data.counts[status] === 0 && <p className="column-empty">Empty</p>}
            </div>
          ))}
        </div>
      )}

      <Panel title="How to use the pipeline" eyebrow="PLAYBOOK">
        <ol className="actions">
          <li><strong>Saved</strong> — interesting role, not applied yet.</li>
          <li><strong>Applied</strong> — submitted on the official site; add the date in notes.</li>
          <li><strong>OA</strong> — online assessment scheduled or completed.</li>
          <li><strong>Interview</strong> — book a live mock on incruit.online first.</li>
          <li><strong>Offer / Rejected</strong> — close the loop and note what to improve.</li>
        </ol>
      </Panel>
    </div>
  )
}
