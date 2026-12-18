import { useEffect, useMemo, useRef, useState } from 'react'
import type { Analysis, Fields, ProfileDetails, Role, RoleFit, RoleFitList, Workspace } from '../api'
import { api } from '../api'
import { MandatoryBreakdown, JourneySteps, Bar, ErrorNote, FieldEditor, Panel, Ring } from '../components'
import { AIStatusBadge, SummaryAssistant, aiMessage, requirementReview, useAIStatus, type AIRequirementReview } from '../ai'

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

function fitTone(score: number) {
  return score >= 80 ? 'good' : score >= 60 ? 'mid' : 'low'
}

function ReviewClauses({ fields, change }: {fields: Fields; change: (fields: Fields) => void}) {
  const { status: ai, loading: aiLoading } = useAIStatus()
  const [hints, setHints] = useState<AIRequirementReview | null>(null)
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')
  const clauses = (fields.review || []).filter(line => line.trim() && line.length <= 500).slice(0, 12)
  async function interpret() {
    setPending(true)
    setError('')
    try {
      setHints(await requirementReview(clauses))
    } catch (err) {
      setError(aiMessage(err, 'Could not review the clauses.'))
    } finally { setPending(false) }
  }
  const ready = ai ? ai.enabled : true
  return <div className="stack-sm">
    <p>The review field contains wording that needs your interpretation. Add the relevant skills to Required or Preferred before comparing.</p>
    <div className="ai-row">
      <AIStatusBadge status={ai} />
      {clauses.length > 0 && <button className="quiet" disabled={pending || aiLoading || !ready} onClick={() => void interpret()}>
        {pending ? 'Checking clauses…' : hints ? 'Check clauses again' : 'Check clauses with local AI'}</button>}
    </div>
    {ai && !ai.enabled && <p className="ai-note" role="status">Local AI is off. Review the wording manually; matching and scoring stay available offline.</p>}
    {hints && <p role="status">{hints.mode === 'offline' ? 'Offline mode. Review the wording manually.'
      : hints.mode === 'fallback' ? 'AI suggestions unavailable. Review the wording manually.'
      : hints.suggestions.length || hints.uncertain?.length
        ? 'AI-assisted review. Check each matched skill against the quotation before adding it.'
        : 'No confident skill matches. Review the wording manually.'}</p>}
    {hints?.suggestions.map((item, index) => <div key={item.clause + item.skill + index} className="ai-match">
      <strong>{item.skill}</strong>
      {item.canonical_id && <span className="pill info">catalogue: {item.canonical_id}</span>}
      {item.span && item.span !== item.skill && <small className="muted"> matched “{item.span}”</small>}
      <blockquote>{item.clause}</blockquote>
      {['required', 'preferred'].map(group => <button className="quiet" key={group}
        disabled={fields.required.includes(item.skill) || fields.preferred.includes(item.skill)}
        onClick={() => change({...fields, [group]: [...fields[group], item.skill]})}>Add as {group}</button>)}
    </div>)}
    {Boolean(hints?.uncertain?.length) && <div className="ai-note">
      <strong>Needs your judgement</strong>
      <p className="fine-print">These phrases are not in the skill catalogue, so they are not offered as skills. Keep or edit them yourself.</p>
      <ul>{hints!.uncertain!.map((item, index) => <li key={item.clause + item.span + index}>
        <strong>{item.span}</strong> · {item.reason}
        <blockquote>{item.clause}</blockquote>
      </li>)}</ul>
    </div>}
    {error && <p className="error" role="alert">{error}</p>}
  </div>
}

const evidenceLabels = [
  ['demonstrated', 'Demonstrated in your résumé'],
  ['associated', 'Project or experience association · verify implementation'],
  ['listed', 'Listed skills · verify with practice'],
  ['academic', 'Academic knowledge'],
]

function RoleEvidence({ item }: { item: RoleFit }) {
  return <details className="role-options">
    <summary>Evidence and next steps for {item.name}</summary>
    {item.projects.length > 0 && <section><h4>Supporting projects</h4><ul>
      {item.projects.map((project, index) => <li key={index}><strong>{project.title}</strong> · {
        project.demonstrated.join(', ') || 'Project association only'} · {project.relevance_points} project points</li>)}
    </ul></section>}
    {evidenceLabels.map(([state, label]) => {
      const rows = item.evidence.filter(row => row.evidence_state === state)
      return rows.length > 0 && <section key={state}><h4>{label}</h4><ul>
        {rows.map(row => <li key={row.skill}><strong>{row.matched_option}</strong> · {row.project || row.source}
          <blockquote>{row.excerpt}</blockquote></li>)}
      </ul></section>
    })}
    <MandatoryBreakdown groups={item.mandatory_status} />
    <p>Missing preferred skills · {item.missing_preferred.join(', ') || 'None'}</p>
    <p>Verified practice answers · {Object.entries(item.verified_answers ?? {}).map(([skill, count]) => `${skill} (${count})`).join(', ') || 'None recorded'}</p>
    {Object.keys(item.coding_answers ?? {}).length > 0 && <p>Correct coding-practice answers by topic · {Object.entries(item.coding_answers ?? {}).map(([topic, n]) => topic + " (" + n + ")").join(", ")}</p>}
    <ul>{item.actions.map(action => <li key={action}>{action}</li>)}</ul>
  </details>
}

const areaLabels: Record<string, string> = {
  languages: 'Programming languages', frontend: 'Frontend', backend: 'Backend',
  databases: 'Databases', ml: 'Machine learning', tools: 'Developer tools', other: 'Other',
  fundamentals: 'CS fundamentals', design: 'UI/UX design tools',
  security: 'Backend / Security', infrastructure: 'Infrastructure & DevOps',
}

function ParsedDetails({ details }: { details: ProfileDetails }) {
  const groups = Object.entries(details.skills).filter(([, values]) => values.length > 0)
  return <Panel title="Structured reading" eyebrow="WHAT WE UNDERSTOOD">
    {details.summary.present
      ? <p className="muted">Summary: {details.summary.lines.join(' ')}</p>
      : <p className="muted">{details.summary.empty_message}</p>}
    {details.education.map((entry, index) => <div key={index}>
      <strong>{entry.institution || 'Education'}</strong>
      <p>{[entry.degree, entry.score, entry.dates, entry.location].filter(Boolean).join(' · ') || 'No degree details found.'}</p>
      {entry.coursework.length > 0 && <p className="muted">Coursework: {entry.coursework.join(', ')}</p>}
    </div>)}
    {details.coursework.length > 0 && <p>Relevant coursework · {details.coursework.join(', ')}</p>}
    {details.certifications.length > 0 && <div>
      <strong>Certifications</strong>
      <ul>{details.certifications.map((item, index) => <li key={index}>
        {[item.title, item.issuer, item.date].filter(Boolean).join(' · ')}
      </li>)}</ul>
    </div>}
    {groups.length > 0 && <div>
      <strong>Skills by area</strong>
      {groups.map(([label, values]) => <p key={label} className="muted">{areaLabels[label] ?? label}: {values.join(', ')}</p>)}
    </div>}
    <p className="muted">{details.experience.present
      ? `Experience entries: ${details.experience.lines.length}`
      : details.experience.empty_message}</p>
    <p className="fine-print">
      {details.projects.length} project(s). Listed skills are kept separate from project stacks
      and from skills demonstrated in a concrete bullet.
    </p>
  </Panel>
}

export default function PreparePage({
  entry,
  go,
  roles,
  workspace,
  roleId,
  onRoleChange,
  reload,
  openAnalysis,
}: {
  go: (page: string) => void
  entry: 'resume' | 'target'
  roles: Role[]
  workspace: Workspace
  roleId: string
  onRoleChange: (role: string) => void
  reload: () => Promise<void>
  openAnalysis: (id: string) => void
}) {
  const hasSaved = Boolean(workspace.profile.raw)
  const [step, setStep] = useState(hasSaved ? (entry === 'target' ? 3 : 2) : 1)
  const [raw, setRaw] = useState(workspace.profile.raw ?? '')
  const [normalizedRaw, setNormalizedRaw] = useState(workspace.profile.normalized_raw ?? '')
  const [columnPages, setColumnPages] = useState(workspace.profile.column_pages ?? [])
  const [sections, setSections] = useState<Fields | null>(workspace.profile.sections ?? null)
  const [details, setDetails] = useState<ProfileDetails | null>(workspace.profile.details ?? null)
  const [fit, setFit] = useState<RoleFitList | null>(null)
  const [search, setSearch] = useState('')
  const [band, setBand] = useState('')
  const [filename, setFilename] = useState('')
  const heading = useRef<HTMLHeadingElement>(null)
  useEffect(() => { heading.current?.focus({ preventScroll: true }); window.scrollTo(0, 0) }, [step])
  const [busy, setBusy] = useState(false)
  const [versions, setVersions] = useState<{ id: string; name: string; created: number; profile: { raw: string; sections: Record<string, string[]>; normalized_raw?: string; column_pages?: number[] } }[]>([])
  const [versionName, setVersionName] = useState('')

  useEffect(() => {
    api<{ items: typeof versions }>('profile/versions')
      .then((res) => setVersions(res.items || []))
      .catch(() => undefined)
  }, [])
  const [error, setError] = useState('')
  const [note, setNote] = useState('')
  const [kind, setKind] = useState('Placement notice')
  const [checker, setChecker] = useState('')
  const [externalFit, setExternalFit] = useState('')
  const [externalAts, setExternalAts] = useState('')
  const [report, setReport] = useState('')
  const [extraSection, setExtraSection] = useState('projects')
  const [extraText, setExtraText] = useState('')
  const companyDraft = useRef({ title: '', notice: '' })
  const [title, setTitle] = useState('')
  const [notice, setNotice] = useState('')
  const [target, setTarget] = useState<Fields | null>(null)

  const templateRole = useRef<string | null>(null)
  const pack = useMemo(() => roles.find((item) => item.id === roleId), [roles, roleId])

  useEffect(() => {
    setColumnPages(workspace.profile.column_pages ?? [])
    setRaw(workspace.profile.raw ?? '')
    setNormalizedRaw(workspace.profile.normalized_raw ?? '')
    setSections(workspace.profile.sections ?? null)
    setDetails(workspace.profile.details ?? null)
  }, [workspace])

  useEffect(() => {
    if (!workspace.profile.raw || step !== 3) return
    let live = true
    setFit(null)
    api<RoleFitList>('profile/role-fit')
      .then(value => { if (live) setFit(value) })
      .catch((err: Error) => live && setError(err.message))
    return () => {
      live = false
    }
  }, [workspace.profile, step])

  useEffect(() => {
    if (!pack || step !== 3 || kind !== 'Role template' || templateRole.current === pack.id) return
    templateRole.current = pack.id
    setTarget(null)
    const built = template(pack)
    setTitle(built.title)
    setNotice(built.notice)
  }, [pack, step, kind])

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
      const result = await api<{ raw: string; normalized_raw?: string; sections: Fields; details?: ProfileDetails; column_pages?: number[] }>('upload', 'POST', form)
      setFilename(file.name)
      setStep(2)
      setColumnPages(result.column_pages ?? [])
      setRaw(result.raw)
      setNormalizedRaw(result.normalized_raw ?? result.raw)
      setSections(result.sections)
      setDetails(result.details ?? null)
      setNote('')
    })
  }

  async function extract() {
    return run(async () => {
      const result = sections ?? await api<Fields>('parse/resume', 'POST', { raw })
      setSections(result)
      setTarget(null)
      setStep(2)
    })
  }

  async function saveResume() {
    if (!sections) return
    return run(async () => {
      await api('profile', 'PUT', { raw, normalized_raw: normalizedRaw || raw, sections, details, column_pages: columnPages })
      await reload()
      setStep(3)
      setNote('Résumé saved. Add the job you want to compare it with.')
    })
  }

  function useRole(id: string) {
    if (kind === 'Placement notice') companyDraft.current = { title, notice }
    onRoleChange(id)
    const next = roles.find((item) => item.id === id)
    if (next) {
      const built = template(next)
      setKind('Role template')
      setTitle(built.title)
      setNotice(built.notice)
      setTarget(null)
    }
    setStep(3)
  }

  async function importText(file: File, destination: 'notice' | 'report') {
    await run(async () => {
      const form = new FormData()
      form.append('file', file)
      const result = await api<{ raw: string }>('documents/text', 'POST', form)
      if (destination === 'report') setReport(result.raw)
      else {
        setNotice(result.raw)
        setTarget(null)
      }
      setNote(`Loaded ${file.name}. Review the text below.`)
    })
  }

  async function importDetail(file: File) {
    await run(async () => {
      const form = new FormData()
      form.append('file', file)
      const result = await api<{ raw: string }>('documents/text', 'POST', form)
      setExtraText(previous => [previous.trim(), result.raw.trim()].filter(Boolean).join('\n'))
      setNote(`Loaded ${file.name}. Edit the text, then add it to the résumé.`)
    })
  }

  function addExtra() {
    if (!sections) return
    const text = extraText.trim()
    if (!text) return
    const lines = text.split('\n').map(line => line.trim()).filter(Boolean)
    setDetails(null)
    setSections({
      ...sections,
      [extraSection]: [...(sections[extraSection] ?? []), ...lines],
    })
    setExtraText('')
    setNote(`Added ${lines.length} line(s) to ${extraSection}. The score will use them when you save.`)
  }

  async function extractTarget() {
    return run(async () => {
      const originalPack = kind === 'Role template' && pack && notice === template(pack).notice
      const result = target ?? (originalPack
        ? { required: pack.required, preferred: pack.preferred, responsibilities: [pack.summary], eligibility: [], deadlines: [] }
        : await api<Fields>('parse/target', 'POST', { raw: notice }))
      setTarget(result)
      setStep(4)
    })
  }

  async function compare() {
    if (!target || !sections) return
    return run(async () => {
      const reference = checker.trim() || externalFit || externalAts || report.trim() ? {
        name: checker.trim(), fit: externalFit === '' ? null : Number(externalFit),
        ats: externalAts === '' ? null : Number(externalAts), notes: report.trim(),
      } : undefined
      const result = await api<Analysis>('analyses', 'POST', { raw: notice, title, kind, target, reference })
      await reload()
      openAnalysis(result.id)
    })
  }

  const visibleRoles = fit?.roles.filter(item => item.name.toLowerCase().includes(search.trim().toLowerCase()) && (!band || item.band === band)) ?? []
  const best = fit?.recommendations?.[0] ?? fit?.best
  const sectionCount = Object.values(sections ?? {}).filter(lines => lines.some(line => line.trim())).length
  const required = target?.required?.filter(line => line.trim()).length ?? 0
  const preferred = target?.preferred?.filter(line => line.trim()).length ?? 0
  const titles = ['Add your résumé', 'Check your résumé', 'Choose your target', 'Check the requirements']

  return (
    <div className="stack">
      <header className="page-head"><div>
        <p className="eyebrow">PREPARATION · STEP {step} OF 6</p>
        <h1 ref={heading} tabIndex={-1}>{titles[step - 1]}</h1>
      </div></header>
      <JourneySteps step={step} />
      <ErrorNote error={error} />
      {(note || busy) && <p className="status">{busy ? 'Working…' : note}</p>}

      {step === 1 && (
        <div className="stack">
          <Panel title="Upload or paste your résumé" eyebrow="STEP 1 · SOURCE">
            <p className="muted">
              Upload your résumé, then review the extracted sections. You can also paste the text.
            </p>
            <div className="grid-2">
              <label className="dropzone">
                <span>Upload PDF, DOCX or TXT</span>
                <small>Up to 5 MB. Scanned PDFs require an available OCR engine.</small>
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
                <h3>What makes a strong résumé?</h3>
                <ul>
                  <li>Projects with the technology, what you built and one result.</li>
                  <li>Skills you can defend in an interview.</li>
                  <li>A GitHub or LinkedIn link near your email.</li>
                </ul>
              </div>
            </div>
            <label>
              <span>Résumé text</span>
              <textarea
                aria-label="Résumé text"
                disabled={busy}
                rows={9}
                value={raw}
                placeholder="Paste your résumé here…"
                onChange={(event) => {
                  setColumnPages([])
                  setRaw(event.target.value)
                  setNormalizedRaw(event.target.value)
                  setSections(null)
                  setDetails(null)
                  setFilename('')
                }}
              />
            </label>
            <div className="button-row">
              <button disabled={busy || !raw.trim()} onClick={() => void extract()}>Read my résumé</button>

            </div>
          </Panel>

        </div>
      )}

      {step === 2 && sections && (
        <div className="stack">
          <Panel title="Check your résumé" eyebrow="STEP 2 · WHAT WE READ">
            <p className="muted">
              {filename || 'Pasted résumé text'} · {sectionCount} populated sections.
              Review these sections before saving. Keyword matching uses your edits.
            </p>
            {sectionCount < 3 && (
              <p className="status warn">
                Only {sectionCount} section(s) were detected. Add the missing details below
                or paste the full text again before saving.
              </p>
            )}
            <fieldset className="wizard-fields" disabled={busy}><FieldEditor fields={sections} onChange={value => { setSections(value); setDetails(null) }} /></fieldset>
            <SummaryAssistant
              sections={sections}
              disabled={busy}
              onApply={(text) => { setSections({ ...sections, summary: [text] }); setDetails(null) }}
            />
            <details className="stack-sm">
              <summary>Saved résumé versions ({versions.length})</summary>
              <div className="stack-sm">
                <div className="jobs-filters-row">
                  <input
                    value={versionName}
                    onChange={(e) => setVersionName(e.target.value)}
                    placeholder="Version name (e.g. Backend v1)"
                    aria-label="Résumé version name"
                  />
                  <button
                    type="button"
                    className="quiet"
                    disabled={busy || !versionName.trim() || !sectionCount}
                    onClick={() => {
                      void (async () => {
                        try {
                          const saved = await api<typeof versions[number]>('profile/versions', 'POST', {
                            name: versionName.trim(),
                            profile: { raw: raw || 'Draft', normalized_raw: raw || 'Draft', sections, column_pages: columnPages },
                          })
                          setVersions((cur) => [saved, ...cur])
                          setVersionName('')
                        } catch (err) {
                          setError(err instanceof Error ? err.message : 'Could not save version.')
                        }
                      })()
                    }}
                  >
                    Save snapshot
                  </button>
                </div>
                {versions.length > 0 && (
                  <div className="stack-sm">
                    {versions.map((v) => (
                      <div className="list-row" key={v.id}>
                        <span>
                          <strong>{v.name}</strong>
                          <small> {new Date(v.created * 1000).toLocaleDateString()}</small>
                        </span>
                        <div className="tag-row">
                          <button
                            type="button"
                            className="quiet"
                            onClick={() => {
                              setSections(v.profile.sections as typeof sections)
                              if (v.profile.raw) setRaw(v.profile.raw)
                              setDetails(null)
                            }}
                          >
                            Load into draft
                          </button>
                          <button
                            type="button"
                            className="quiet"
                            onClick={() => {
                              void api(`profile/versions/${v.id}`, 'DELETE').then(() => {
                                setVersions((cur) => cur.filter((item) => item.id !== v.id))
                              }).catch(() => undefined)
                            }}
                          >
                            Delete
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </details>
            <div className="button-row">
              <button disabled={busy || !sectionCount} onClick={() => void saveResume()}>Save résumé and choose target</button>
              <button className="quiet" disabled={busy} onClick={() => setStep(1)}>Back to source</button>
            </div>
          </Panel>

          {details && <ParsedDetails details={details} />}

          <Panel title="Add anything the parser missed" eyebrow="UPLOAD OR TYPE">
            <p className="muted">
              PDFs with two columns, tables or unusual headings are often read badly.
              Add the missing projects, skills, internships or achievements here. We
              append the text to the section you choose, so nothing is invented.
            </p>
            <div className="form-grid">
              <label>
                <span>Where should it go?</span>
                <select value={extraSection} onChange={event => setExtraSection(event.target.value)}>
                  <option value="projects">Projects</option>
                  <option value="experience">Experience / internship</option>
                  <option value="skills">Skills</option>
                  <option value="certifications">Certifications</option>
                  <option value="achievements">Achievements</option>
                  <option value="education">Education</option>
                  <option value="summary">Summary / profile</option>
                </select>
              </label>
              <label>
                <span>Upload supporting text</span>
                <small>PDF, DOCX or TXT. The text is loaded below so you can check it first.</small>
                <input
                  type="file"
                  accept=".pdf,.docx,.txt"
                  disabled={busy}
                  onChange={event => {
                    const file = event.target.files?.[0]
                    event.target.value = ''
                    if (file) void importDetail(file)
                  }}
                />
              </label>
            </div>
            <label>
              <span>Missing details</span>
              <textarea
                rows={5}
                maxLength={100000}
                value={extraText}
                disabled={busy}
                placeholder={'One item per line, for example:\nBuilt a library tracker with Java and MySQL for 500 students.\nReduced report time by 40%.'}
                onChange={event => setExtraText(event.target.value)}
              />
            </label>
            <div className="button-row">
              <button className="quiet" disabled={busy || !extraText.trim()} onClick={addExtra}>Add to {extraSection}</button>
            </div>
            <p className="fine-print">
              Only add things you actually did. This app is a checklist and a coach,
              not a real ATS.
            </p>
          </Panel>
        </div>
      )}

      {step === 3 && (
        <div className="stack">
          <Panel
            title="Recommended careers"
            eyebrow="BASED ON YOUR SAVED RÉSUMÉ"
            actions={fit ? <small className="muted">Ranked across {fit.roles.length} role packs</small> : undefined}
          >
            {!fit ? (
              <p>{error ? 'Role ranking is unavailable. You can still choose a target below.' : 'Calculating role matches from your saved résumé…'}</p>
            ) : (
              <>
                {best && (
                  <div className="best-fit">
                    <Ring score={best.readiness} size={88} caption="readiness" />
                    <div className="stack-sm">
                      <div>
                        <p className="eyebrow">HIGHEST EVIDENCE-BASED READINESS</p>
                        <h3>{best.name}</h3>
                        <p className="muted">{best.band} · Required keywords {best.required_score ?? '—'}% · Target-specific ATS estimate {best.ats_score}%</p>
                      </div>
                      <p className="fine-print">{best.explanation}</p>
                      <div className="tag-row">
                        {best.mandatory_status.demonstrated.length > 0 && (
                          <span className="pill good">Demonstrated: {best.mandatory_status.demonstrated.join(', ')}</span>
                        )}
                        {(best.mandatory_status.associated.length + best.mandatory_status.academic_or_listed.length + best.mandatory_status.verify.length) > 0 && (
                          <span className="pill mid">
                            Verify: {[...best.mandatory_status.associated, ...best.mandatory_status.academic_or_listed, ...best.mandatory_status.verify].join(', ')}
                          </span>
                        )}
                        {best.mandatory_status.missing.length > 0 && (
                          <span className="pill low">Missing: {best.mandatory_status.missing.join(', ')}</span>
                        )}
                      </div>
                      <details><summary>How readiness is calculated</summary><ul>
                        {best.breakdown.map(part => <li key={part.label}>{part.label} · {part.score}% with {(part.weight * 100).toFixed(1)}% weight</li>)}
                      </ul></details>
                      <p className="fine-print">Résumé format checklist {best.format_score}% · Target keyword coverage {best.keyword_score}%.
                        The target-specific ATS estimate averages these two scores. Readiness measures résumé evidence for this role.</p>
                    </div>
                    <button disabled={busy} onClick={() => useRole(best.id)}>Use {best.name} →</button>
                  </div>
                )}
                {fit.roles.filter(item => item.id !== best?.id).length > 0 && (
                  <div className="stack-sm">
                    <p className="eyebrow">TOP ALTERNATIVE CAREERS</p>
                    <div className="grid-3">
                      {fit.roles.filter(item => item.id !== best?.id).slice(0, 3).map(item => (
                        <article className="alt-fit-card" key={item.id}>
                          <div className="fit-card-head">
                            <strong>{item.name}</strong>
                            <span className={`pill ${fitTone(item.readiness)}`}>{item.readiness}%</span>
                          </div>
                          <Bar value={item.readiness} label="Evidence readiness" />
                          <p className="fine-print">
                            Keywords {item.keyword_score}% · ATS {item.ats_score}% · {item.band}
                          </p>
                          <button className="quiet" disabled={busy} onClick={() => useRole(item.id)}>
                            {item.id === roleId ? 'Selected' : 'Compare role'}
                          </button>
                        </article>
                      ))}
                    </div>
                  </div>
                )}
                {fit.recommendations && <details className="role-options">
                  <summary>Top five roles by readiness</summary>
                  {fit.recommendations.map(item => <article key={item.id}>
                    <h4>{item.name} · {item.readiness}% readiness</h4>
                    <p>{item.explanation}</p>
                    <RoleEvidence item={item} />
                  </article>)}
                </details>}
                {fit.paths.length > 0 && <details className="role-options">
                  <summary>Career paths supported by your evidence</summary>
                  {fit.paths.map(path => <article key={path.role}>
                    <h4>{path.kind} · {path.name}</h4>
                    <p>Demonstrated requirements · {path.demonstrated.join(', ')}</p>
                    <p>Missing requirements · {path.missing.join(', ') || 'None'}</p>
                    <button className="quiet" onClick={() => useRole(path.role)}>Use {path.name}</button>
                  </article>)}
                </details>}
                <details className="role-options"><summary>Compare all {fit.roles.length} roles</summary>
                  <label>Search roles<input type="search" value={search} onChange={e => setSearch(e.target.value)} /></label>
                  <label>Readiness band<select value={band} onChange={e => setBand(e.target.value)}>
                    <option value="">All readiness bands</option>
                    {['Strong match', 'Promising', 'Developing', 'Early'].map(value => <option key={value}>{value}</option>)}
                  </select></label>
                  <div className="role-fit-grid">
                  {visibleRoles.length === 0 && <p role="status">No roles match these filters.</p>}
                  {visibleRoles.map((item) => (
                    <article className={`fit-card ${item.id === roleId ? 'active' : ''}`} key={item.id}>
                      <div className="fit-card-head">
                        <strong>{item.name}</strong>
                        <span className={`pill ${fitTone(item.readiness)}`}>{item.readiness}% readiness</span>
                      </div>
                      <Bar value={item.readiness} />
                      <p className="muted">{item.band}</p>
                      <RoleEvidence item={item} />
                      <button className="quiet" disabled={busy} onClick={() => useRole(item.id)}>{item.id === roleId ? 'Selected' : 'Use this role'}</button>
                    </article>
                  ))}
                </div></details>
                {best && <button className="quiet" onClick={() => { onRoleChange(best.id); go('Practice') }}>Practise for {best.name}</button>}
              </>
            )}
          </Panel>
          <Panel title="Add the job description">
            <p>Use the employer’s posting for the role you want to check. If you’re exploring roles, you can choose a template instead.</p>
            <form onSubmit={event => { event.preventDefault(); void extractTarget() }}>
            <fieldset className="wizard-fields" disabled={busy}>
            <div className="form-grid">
              <label>
                <span>Starting point</span>
                <select value={kind} onChange={(event) => {
                  const value = event.target.value
                  if (kind === 'Placement notice') companyDraft.current = { title, notice }
                  setKind(value)
                  setTarget(null)
                  if (value === 'Placement notice') {
                    setTitle(companyDraft.current.title)
                    setNotice(companyDraft.current.notice)
                  } else if (pack) {
                    const built = template(pack)
                    setTitle(built.title)
                    setNotice(built.notice)
                  }
                }}>
                  <option value="Placement notice">My job description</option>
                  <option value="Role template">Use a role template</option>
                </select>
              </label>
              {kind === 'Role template' && <label>
                <span>Role pack</span>
                <select value={roleId} onChange={(event) => useRole(event.target.value)}>
                  {roles.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
                </select>
              </label>}
            </div>
            <label>
              <span>Job title (required)</span>
              <input required maxLength={180} value={title} onChange={(event) => setTitle(event.target.value)} placeholder="e.g. Zoho Software Engineer" />
            </label>
            {kind === 'Placement notice' && <label className="dropzone">
              <span>Upload a job description</span>
              <small>Text-based PDF, DOCX or UTF-8 TXT, up to 5 MB. You can also paste the posting below.</small>
              <input type="file" aria-label="Upload a job description" accept=".pdf,.docx,.txt" onChange={event => {
                const file = event.target.files?.[0]
                event.target.value = ''
                if (file) void importText(file, 'notice')
              }} />
            </label>}
            <label>
              <span>{kind === 'Placement notice' ? 'Job description text (required)' : 'Role template text'}</span>
              <textarea aria-label={kind === 'Placement notice' ? 'Job description text (required)' : 'Role template text'} required maxLength={100000} rows={8} placeholder="Paste the posting here, including required and preferred skills." value={notice} onChange={(event) => {
                setNotice(event.target.value)
                setTarget(null)
              }} />
            </label>
            <details className="role-options">
              <summary>Compare with a checker you already use (optional)</summary>
              <p>
                If you ran the same résumé and job through another checker, enter the
                numbers it reported. The analysis will show them beside this app’s
                numbers and explain why the two can differ.
              </p>
              <label><span>Checker name</span><input value={checker} maxLength={150} onChange={event => setChecker(event.target.value)} /></label>
              <div className="form-grid">
                <label><span>Reported fit (%)</span><input type="number" min="0" max="100" step="any" value={externalFit} onChange={event => setExternalFit(event.target.value)} /></label>
                <label><span>Reported ATS (%)</span><input type="number" min="0" max="100" step="any" value={externalAts} onChange={event => setExternalAts(event.target.value)} /></label>
              </div>
              <label><span>Upload checker report</span><small>PDF, DOCX or TXT, up to 5 MB. Uploading fills in the report text below.</small>
                <input type="file" aria-label="Upload checker report" accept=".pdf,.docx,.txt" onChange={event => {
                  const file = event.target.files?.[0]
                  event.target.value = ''
                  if (file) void importText(file, 'report')
                }} />
              </label>
              <label><span>Report text or notes</span><textarea rows={4} maxLength={100000} value={report} onChange={event => setReport(event.target.value)} /></label>
            </details>
            <div className="button-row">
              <button type="submit" disabled={busy || !notice.trim() || !title.trim()}>Review job requirements</button>
              <button type="button" className="quiet" disabled={busy} onClick={() => setStep(2)}>Back to résumé</button>
            </div>
            </fieldset>
            </form>
          </Panel>




        </div>
      )}
      {step === 4 && target && (
        <Panel title={title}>
          <p className="muted">{required} required · {preferred} preferred. Edit the extracted requirements to match the notice.</p>
          <fieldset className="wizard-fields" disabled={busy}><FieldEditor fields={target} onChange={setTarget} /></fieldset>
          {Boolean(target.review?.length) && <ReviewClauses key={JSON.stringify(target.review)} fields={target} change={setTarget} />}
          {required + preferred === 0 && <p className="status">Add at least one required or preferred skill to calculate a match.</p>}
          <div className="button-row">
            <button disabled={busy || !title.trim() || required + preferred === 0} onClick={() => void compare()}>Compare with my résumé</button>
            <button className="quiet" disabled={busy} onClick={() => setStep(3)}>Back to target</button>
          </div>
        </Panel>
      )}

      {workspace.items.length > 0 && step === 3 && (
        <Panel title="Saved analyses" eyebrow="HISTORY">
          <div className="stack-sm">
            {workspace.items.map((item) => (
              <button className="list-row" key={item.id} onClick={() => openAnalysis(item.id)}>
                <span><strong>{item.title}</strong><small>Open review and improved résumé</small></span>
                <span>→</span>
              </button>
            ))}
          </div>
        </Panel>
      )}
    </div>
  )
}
