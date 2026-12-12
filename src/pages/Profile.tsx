import { useEffect, useState } from 'react'
import type { Fields, Insights, Profile, Role, Workspace } from '../api'
import { api } from '../api'
import { ErrorNote, FieldEditor, Panel, Ring, Tag } from '../components'

export default function ProfilePage({
  workspace,
  role,
  reload,
  go,
}: {
  workspace: Workspace
  role: Role | undefined
  reload: () => Promise<void>
  go: (page: string) => void
}) {
  const [raw, setRaw] = useState(workspace.profile.raw ?? '')
  const [columnPages, setColumnPages] = useState(workspace.profile.column_pages ?? [])
  const [sections, setSections] = useState<Fields | null>(workspace.profile.sections ?? null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [note, setNote] = useState('')
  const [preview, setPreview] = useState<Insights | null>(null)

  useEffect(() => {
    setColumnPages(workspace.profile.column_pages ?? [])
    setRaw(workspace.profile.raw ?? '')
    setSections(workspace.profile.sections ?? null)
  }, [workspace])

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

  async function upload(file: File) {
    return run(async () => {
      const form = new FormData()
      form.append('file', file)
      const result = await api<{ raw: string; sections: Fields; column_pages?: number[] }>('upload', 'POST', form)
      setColumnPages(result.column_pages ?? [])
      setRaw(result.raw)
      setSections(result.sections)
      setPreview(null)
      setNote('File read. Review the sections before saving.')
    })
  }

  async function save() {
    if (!sections) return
    return run(async () => {
      await api('profile', 'PUT', { raw, sections, column_pages: columnPages })
      await reload()
      setNote('Master résumé saved. Every target keeps this version intact.')
    })
  }

  async function checkAts() {
    return run(async () => {
      if (sections) {
        await api('profile', 'PUT', { raw, sections, column_pages: columnPages })
        await reload()
      }
      const result = await api<Insights>(`profile/insights?role=${role?.id ?? 'software-engineer'}`)
      setPreview(result)
      setNote('ATS preview updated from your current profile.')
    })
  }

  const completeness = sections
    ? [
        { label: 'Education', pass: Boolean(sections.education?.some(Boolean)) },
        { label: 'Skills', pass: Boolean(sections.skills?.some(Boolean)) },
        { label: 'Projects or experience', pass: Boolean(sections.projects?.some(Boolean) || sections.experience?.some(Boolean)) },
        { label: 'Achievements', pass: Boolean(sections.achievements?.some(Boolean)) },
        { label: 'Summary', pass: Boolean(sections.summary?.some(Boolean)) },
      ]
    : []

  return (
    <div className="stack">
      <header className="page-head">
        <div>
          <p className="eyebrow">MASTER PROFILE</p>
          <h1>Your one source of truth</h1>
          <p className="lede">Keep every project and skill here. Each target gets its own tailored version without changing this master.</p>
        </div>
        {role && <Tag tone="info">Target: {role.name}</Tag>}
      </header>

      <ErrorNote error={error} />
      {(note || busy) && <p className="status">{busy ? 'Working…' : note}</p>}

      <Panel title="Upload or paste" eyebrow="STEP 1">
        <div className="grid-2">
          <label className="dropzone">
            <span>Upload PDF, DOCX or TXT</span>
            <small>Text-based files up to 5 MB. Scans should be pasted as text.</small>
            <input
              type="file"
              accept=".pdf,.docx,.txt"
              disabled={busy}
              onChange={(event) => {
                const file = event.target.files?.[0]
                if (file) void upload(file)
              }}
            />
          </label>
          <div className="hint-card">
            <h3>What makes a strong master?</h3>
            <ul>
              <li>Projects with the technology, what you built and one result.</li>
              <li>Skills you can defend in an interview.</li>
              <li>Links to GitHub, LinkedIn or a live demo.</li>
            </ul>
          </div>
        </div>
        <label>
          <span>Résumé text</span>
          <textarea
            rows={9}
            value={raw}
            placeholder="Paste your résumé here…"
            onChange={(event) => {
              setColumnPages([])
              setRaw(event.target.value)
              setSections(null)
              setPreview(null)
            }}
          />
        </label>
        <div className="button-row">
          <button disabled={busy || !raw.trim()} onClick={() => void run(async () => {
            const result = await api<Fields>('parse/resume', 'POST', { raw })
            setSections(result)
            setNote('Sections extracted. Fix anything that landed in the wrong place.')
          })}>Extract sections</button>
          {sections && <button className="quiet" disabled={busy} onClick={() => void save()}>Save master résumé</button>}
        </div>
      </Panel>

      {sections && (
        <Panel title="Review extracted sections" eyebrow="STEP 2">
          <p className="muted">Edit freely. The quality of this profile drives every score on the dashboard.</p>
          <FieldEditor fields={sections} onChange={setSections} />
          <div className="button-row">
            <button disabled={busy} onClick={() => void save()}>Save master résumé</button>
            <button className="quiet" disabled={busy || !raw.trim()} onClick={() => void checkAts()}>Check ATS</button>
          </div>
        </Panel>
      )}

      <div className="grid-2">
        <Panel title="Profile checklist" eyebrow="COMPLETENESS">
          {sections ? (
            <div className="check-list">
              {completeness.map((item) => (
                <p key={item.label} className={item.pass ? 'check-ok' : 'check-todo'}>
                  <span aria-hidden="true">{item.pass ? '✓' : '○'}</span>{item.label}
                </p>
              ))}
            </div>
          ) : <p className="muted">Extract or paste your résumé to see the checklist.</p>}
          {workspace.profile.raw && (
            <button className="quiet" onClick={() => go('Prepare')}>Now choose a target →</button>
          )}
        </Panel>

        {preview && (
          <Panel title={`ATS-style preview · ${preview.ats.score}/100`} eyebrow={role?.name ?? 'CURRENT PROFILE'}>
            <div className="preview-head">
              <Ring score={preview.ats.score} size={92} caption="checklist" />
              <div>
                <p><strong>{preview.role_fit}%</strong> keyword fit for {role?.name ?? 'selected role'}</p>
                <p className="muted">
                  Required {preview.required_score ?? '—'}% · Preferred {preview.preferred_score ?? '—'}% ·
                  evidence {preview.evidence_score}%
                </p>
                <p className="fine-print">{preview.next_actions[0]}</p>
              </div>
            </div>
            <div className="check-list">
              {preview.ats.checks.map((check) => (
                <p key={check.key} className={check.pass ? 'check-ok' : 'check-todo'}>
                  <span aria-hidden="true">{check.pass ? '✓' : '○'}</span>
                  <span><strong>{check.label}</strong> — {check.detail}</span>
                </p>
              ))}
            </div>
            <button className="quiet" onClick={() => void checkAts()}>Refresh preview</button>
          </Panel>
        )}
      </div>

      {!sections && !raw && <p className="muted">Paste your résumé above to get started.</p>}
    </div>
  )
}
