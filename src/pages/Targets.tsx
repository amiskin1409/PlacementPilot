import { useEffect, useMemo, useRef, useState } from 'react'
import type { Analysis, Fields, Role, Workspace } from '../api'
import { api } from '../api'
import { ErrorNote, FieldEditor, Panel, Tag } from '../components'

function template(pack: Role): { title: string; notice: string } {
  return {
    title: `${pack.name} preparation`,
    notice: [
      `Role: ${pack.name}`,
      `Required skills: ${pack.required.join(', ')}`,
      `Preferred skills: ${pack.preferred.join(', ')}`,
      `Responsibilities: ${pack.summary}`,
    ].join('\n'),
  }
}

export default function TargetsPage({
  roles,
  workspace,
  roleId,
  onRoleChange,
  reload,
  openAnalysis,
}: {
  roles: Role[]
  workspace: Workspace
  roleId: string
  onRoleChange: (role: string) => void
  reload: () => Promise<void>
  openAnalysis: (id: string) => void
}) {
  const pack = roles.find((item) => item.id === roleId)
  const initial = useMemo(() => (pack ? template(pack) : { title: '', notice: '' }), [pack])
  const [kind, setKind] = useState('Role template')
  const [title, setTitle] = useState(initial.title)
  const [notice, setNotice] = useState(initial.notice)
  const [target, setTarget] = useState<Fields | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [note, setNote] = useState('')
  const previousRole = useRef(roleId)

  useEffect(() => {
    if (previousRole.current === roleId) return
    previousRole.current = roleId
    if (kind !== 'Role template') return
    const next = roles.find((item) => item.id === roleId)
    if (!next) return
    const built = template(next)
    setTitle(built.title)
    setNotice(built.notice)
    setTarget(null)
    setNote('')
  }, [roleId])

  function chooseRole(id: string) {
    onRoleChange(id)
    const next = roles.find((item) => item.id === id)
    if (next) {
      const built = template(next)
      setTitle(built.title)
      setNotice(built.notice)
      setTarget(null)
      setKind('Role template')
      setNote('')
    }
  }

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

  return (
    <div className="stack">
      <header className="page-head">
        <div>
          <p className="eyebrow">TARGET</p>
          <h1>Tailor to a real role</h1>
          <p className="lede">Pick a role pack or paste a company's placement notice. Correct the extraction, then compare it with your evidence.</p>
        </div>
      </header>

      <ErrorNote error={error} />
      {(note || busy) && <p className="status">{busy ? 'Working…' : note}</p>}

      <div className="grid-2">
        <Panel title="Choose a starting point" eyebrow="SOURCE">
          <label>
            <span>Role pack</span>
            <select value={roleId} disabled={busy} onChange={(event) => chooseRole(event.target.value)}>
              {roles.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
            </select>
          </label>
          {pack && (
            <>
              <p className="muted">{pack.summary}</p>
              <div className="tag-row">
                {pack.required.map((skill) => <Tag key={skill} tone="good">{skill}</Tag>)}
                {pack.preferred.map((skill) => <Tag key={skill} tone="info">{skill}</Tag>)}
              </div>
            </>
          )}
          <label>
            <span>Target type</span>
            <select value={kind} onChange={(event) => {
              const value = event.target.value
              setKind(value)
              setTarget(null)
              if (value === 'Placement notice') {
                setTitle('Java Backend Internship · Demo')
                setNotice(workspace.sample)
              } else if (pack) {
                const built = template(pack)
                setTitle(built.title)
                setNotice(built.notice)
              }
            }}>
              <option>Role template</option>
              <option>Placement notice</option>
            </select>
          </label>
          <button className="quiet" disabled={busy} onClick={() => {
            setKind('Placement notice')
            setTitle('Java Backend Internship · Demo')
            setNotice(workspace.sample)
            setTarget(null)
          }}>Use demo internship</button>
        </Panel>

        <Panel title="What this role expects" eyebrow={pack?.name ?? 'ROLE'}>
          {pack ? (
            <>
              <h3>Interview topics</h3>
              <div className="tag-row">{pack.interviewTopics.map((topic) => <Tag key={topic}>{topic}</Tag>)}</div>
              <h3>Project ideas that prove the skills</h3>
              <div className="stack-sm">
                {pack.projectIdeas.map((idea) => (
                  <article className="idea" key={idea.title}>
                    <strong>{idea.title}</strong>
                    <p>{idea.brief}</p>
                    <div className="tag-row">{idea.skills.map((skill) => <Tag key={skill} tone="info">{skill}</Tag>)}</div>
                  </article>
                ))}
              </div>
            </>
          ) : <p className="muted">Choose a role pack to see expectations.</p>}
        </Panel>
      </div>

      <Panel title="Target description" eyebrow="EDIT">
        <label>
          <span>Target name</span>
          <input value={title} onChange={(event) => setTitle(event.target.value)} placeholder="e.g. Zoho Software Engineer" />
        </label>
        <label>
          <span>{kind} text</span>
          <textarea rows={8} value={notice} onChange={(event) => {
            setNotice(event.target.value)
            setTarget(null)
          }} />
        </label>
        <div className="button-row">
          <button disabled={busy || !notice.trim()} onClick={() => void run(async () => {
            const result = await api<Fields>('parse/target', 'POST', { raw: notice })
            setTarget(result)
            setNote('Requirements extracted. Add anything the parser missed before saving.')
          })}>Extract requirements</button>
        </div>
      </Panel>

      {target && (
        <Panel title="Review requirements" eyebrow="CORRECT BEFORE SCORING">
          <p className="muted">One item per line. You can add skills the parser does not know; they will be scored as ordinary requirements.</p>
          <FieldEditor fields={target} onChange={setTarget} />
          <div className="button-row">
            <button disabled={busy || !title.trim()} onClick={() => void run(async () => {
              const result = await api<Analysis>('analyses', 'POST', { raw: notice, title, kind, target })
              await reload()
              openAnalysis(result.id)
            })}>Save and compare</button>
            <button className="quiet" disabled={busy} onClick={() => setTarget(null)}>Discard extraction</button>
          </div>
        </Panel>
      )}

      <Panel title="Saved analyses" eyebrow="HISTORY">
        {workspace.items.length === 0 ? (
          <p className="muted">Nothing saved yet. Create your first comparison above.</p>
        ) : (
          <div className="stack-sm">
            {workspace.items.map((item) => (
              <button className="list-row" key={item.id} onClick={() => openAnalysis(item.id)}>
                <span><strong>{item.title}</strong><small>Open tailored résumé and insights</small></span>
                <span>→</span>
              </button>
            ))}
          </div>
        )}
      </Panel>
    </div>
  )
}
