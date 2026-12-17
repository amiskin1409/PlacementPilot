import { useEffect, useState, type FormEvent } from 'react'
import type { Application, Job, JobPreferences, JobsResponse, Role, Tracker } from '../api'
import { api, when } from '../api'
import { Empty, ErrorNote, Loading, Panel, Ring, Tag } from '../components'

type Preview = {
  required: string[]
  preferred: string[]
  responsibilities: string[]
  eligibility: string[]
  deadlines: string[]
  review?: string[]
}

const EMPLOYMENT = ['internship', 'fresher', 'entry-level', 'full-time']
const MODES = ['remote', 'hybrid', 'onsite']

function badge(job: Job) {
  if (job.verification === 'synthetic') return ['Sample data', 'info'] as const
  if (job.provider === 'manual') return ['Imported by you', 'mid'] as const
  return ['Live listing', 'good'] as const
}

export default function JobsPage({
  roles,
  roleId,
  go,
  onTracked,
  openAnalysis,
}: {
  roles: Role[]
  roleId: string
  go: (page: string) => void
  onTracked: () => void
  openAnalysis: (id: string) => void
}) {
  const [data, setData] = useState<JobsResponse | null>(null)
  const [error, setError] = useState('')
  const [note, setNote] = useState('')
  const [busy, setBusy] = useState(false)
  const [q, setQ] = useState('')
  const [role, setRole] = useState(roleId)
  const [location, setLocation] = useState('')
  const [workMode, setWorkMode] = useState('')
  const [employment, setEmployment] = useState('')
  const [experience, setExperience] = useState('')
  const [minMatch, setMinMatch] = useState(0)
  const [deadlineDays, setDeadlineDays] = useState(0)
  const [savedOnly, setSavedOnly] = useState(false)
  const [mine, setMine] = useState(false)
  const [remote, setRemote] = useState(false)
  const [sort, setSort] = useState('recommend')
  const [includeLive, setIncludeLive] = useState(false)
  const [refreshNonce, setRefreshNonce] = useState(0)
  const [tracked, setTracked] = useState<Record<string, Application>>({})
  const [prefs, setPrefs] = useState<JobPreferences | null>(null)
  const [prefLocations, setPrefLocations] = useState('')
  const [prefModes, setPrefModes] = useState<string[]>([])
  const [prefEmployment, setPrefEmployment] = useState<string[]>([])
  const [prefRemote, setPrefRemote] = useState(true)
  const [importing, setImporting] = useState(false)
  const [preview, setPreview] = useState<Preview | null>(null)
  const [requiredDraft, setRequiredDraft] = useState('')
  const [preferredDraft, setPreferredDraft] = useState('')

  useEffect(() => {
    setRole(roleId)
  }, [roleId])

  useEffect(() => {
    api<Tracker>('tracker')
      .then((value) => {
        const map: Record<string, Application> = {}
        for (const item of value.items) map[item.job] = item
        setTracked(map)
      })
      .catch(() => undefined)
  }, [refreshNonce])

  useEffect(() => {
    api<JobPreferences>('jobs/preferences')
      .then((value) => {
        setPrefs(value)
        setPrefLocations(value.locations.join(', '))
        setPrefModes(value.work_modes)
        setPrefEmployment(value.employment_types)
        setPrefRemote(value.include_remote)
      })
      .catch(() => undefined)
  }, [])

  useEffect(() => {
    let live = true
    const params = new URLSearchParams()
    if (q) params.set('q', q)
    if (role) params.set('role', role)
    if (location) params.set('location', location)
    if (workMode) params.set('work_mode', workMode)
    if (employment) params.set('employment_type', employment)
    if (experience) params.set('experience', experience)
    if (minMatch) params.set('min_match', String(minMatch))
    if (deadlineDays) params.set('deadline_days', String(deadlineDays))
    if (savedOnly) params.set('saved_only', 'true')
    if (mine) params.set('mine', 'true')
    if (remote) params.set('remote', 'true')
    if (includeLive) params.set('live', 'true')
    params.set('sort', sort)
    setBusy(true)
    api<JobsResponse>('jobs?' + params.toString())
      .then((value) => live && setData(value))
      .catch((err: Error) => live && setError(err.message))
      .finally(() => live && setBusy(false))
    return () => {
      live = false
    }
  }, [q, role, location, workMode, employment, experience, minMatch, deadlineDays,
      savedOnly, mine, remote, sort, includeLive, refreshNonce])

  async function act(task: () => Promise<void>) {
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

  function toggleSave(job: Job) {
    return act(async () => {
      const value = await api<{ saved: boolean }>(`jobs/${job.id}/save`, 'POST')
      setData((current) => current ? {
        ...current,
        jobs: current.jobs.map((item) => item.id === job.id ? { ...item, saved: value.saved } : item),
      } : current)
      if (savedOnly) setRefreshNonce(current => current + 1)
      setNote(value.saved ? `${job.role} saved.` : `${job.role} removed from saved jobs.`)
    })
  }

  function refreshLive() {
    return act(async () => {
      const value = await api<{ fetched: number }>('jobs/refresh', 'POST', {
        role_id: role || roleId,
        location,
      })
      setIncludeLive(true)
      setRefreshNonce((current) => current + 1)
      setNote(
        value.fetched
          ? `Imported ${value.fetched} live listing(s). Always apply on the official site.`
          : 'The provider returned no listings; the curated set is still shown.',
      )
    })
  }

  function track(job: Job) {
    return act(async () => {
      const application = await api<Application>('tracker', 'POST', { job_id: job.id, status: 'saved' })
      setTracked((current) => ({ ...current, [job.id]: application }))
      onTracked()
      setNote(`${job.company} added to your tracker. Move it to Applied once you submit on their site.`)
    })
  }

  function analyze(job: Job) {
    return act(async () => {
      const created = await api<{ id: string }>(`jobs/${job.id}/analysis`, 'POST')
      setNote(`Created a target analysis for ${job.company}.`)
      openAnalysis(created.id)
    })
  }

  function removeImport(job: Job) {
    return act(async () => {
      if (!window.confirm(`Remove the imported opportunity at ${job.company}?`)) return
      await api(`jobs/${job.id}`, 'DELETE')
      setRefreshNonce((current) => current + 1)
      setNote('Imported opportunity removed.')
    })
  }

  function savePreferences() {
    return act(async () => {
      const value = await api<JobPreferences>('jobs/preferences', 'PUT', {
        locations: prefLocations.split(',').map((item) => item.trim()).filter(Boolean),
        work_modes: prefModes,
        employment_types: prefEmployment,
        preferred_role_id: role,
        include_remote: prefRemote,
      })
      setPrefs(value)
      setRefreshNonce((current) => current + 1)
      setNote('Search preferences saved. Missing job details are never treated as a mismatch.')
    })
  }

  function previewImport(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const fields = new FormData(event.currentTarget)
    return act(async () => {
      const value = await api<Preview>('jobs/import/preview', 'POST', {
        description: String(fields.get('description') ?? ''),
      })
      setPreview(value)
      setRequiredDraft(value.required.join(', '))
      setPreferredDraft(value.preferred.join(', '))
      setNote('Requirements extracted. Review them before saving.')
    })
  }

  function saveImport(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const fields = new FormData(event.currentTarget)
    const split = (value: string) => value.split(',').map((item) => item.trim()).filter(Boolean)
    return act(async () => {
      const value = await api<Job & { duplicate: boolean }>('jobs/import', 'POST', {
        company: fields.get('company'),
        title: fields.get('title'),
        description: fields.get('description'),
        location: fields.get('location'),
        apply_url: fields.get('url'),
        deadline: fields.get('deadline') || null,
        employment_type: fields.get('employment_type'),
        work_mode: fields.get('work_mode'),
        required: split(requiredDraft),
        preferred: split(preferredDraft),
      })
      setImporting(false)
      setPreview(null)
      setRefreshNonce((current) => current + 1)
      setNote(value.duplicate
        ? 'That opportunity was already imported; the existing record is shown.'
        : 'Opportunity imported and parsed. Sample rows stay labelled.')
    })
  }

  const filterLocation = (name: string) => setLocation(name)

  return (
    <div className="stack">
      <header className="page-head">
        <div>
          <p className="eyebrow">JOBS</p>
          <h1>Matched openings</h1>
          <p className="lede">Ranked by evidence in your profile. Apply on the company's official page — PlacementPilot never auto-submits.</p>
        </div>
        <div className="button-row">
          <Tag tone={data?.live.enabled ? 'good' : 'info'}>
            {data?.live.enabled ? `Live: ${data.live.provider}` : 'Curated roles'}
          </Tag>
          <button className="quiet" onClick={() => go('Tracker')}>Open tracker</button>
        </div>
      </header>

      <ErrorNote error={error} />
      {(note || busy) && <p className="status">{busy ? 'Refreshing matches…' : note}</p>}

      <details className="panel">
        <summary>Search preferences (location, mode, stage)</summary>
        <div className="form-grid">
          <label><span>Preferred locations (comma separated)</span>
            <input value={prefLocations} placeholder="Bengaluru, Pune" onChange={(event) => setPrefLocations(event.target.value)} />
          </label>
          <label><span>Preferred career</span>
            <select value={role} onChange={(event) => setRole(event.target.value)}>
              <option value="">Any role</option>
              {roles.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
            </select>
          </label>
        </div>
        <div className="tag-row">
          {MODES.map((mode) => <label className="check inline" key={mode}>
            <input type="checkbox" checked={prefModes.includes(mode)} onChange={(event) => setPrefModes(
              event.target.checked ? [...prefModes, mode] : prefModes.filter((item) => item !== mode),
            )} />{mode === 'onsite' ? 'On-site' : mode[0].toUpperCase() + mode.slice(1)}
          </label>)}
          {EMPLOYMENT.map((kind) => <label className="check inline" key={kind}>
            <input type="checkbox" checked={prefEmployment.includes(kind)} onChange={(event) => setPrefEmployment(
              event.target.checked ? [...prefEmployment, kind] : prefEmployment.filter((item) => item !== kind),
            )} />{kind}
          </label>)}
          <label className="check inline"><input type="checkbox" checked={prefRemote} onChange={(event) => setPrefRemote(event.target.checked)} />Include remote</label>
        </div>
        <div className="button-row" style={{ marginTop: '.65rem' }}>
          <button disabled={busy} onClick={() => void savePreferences()}>Save preferences</button>
          {prefs && <small>Remote included: {prefs.include_remote ? 'yes' : 'no'} · locations {prefs.locations.length || 'any'}</small>}
        </div>
      </details>

      <Panel className="stack-sm">
        <div className="filters">
          <label className="search"><span>Search</span><input value={q} placeholder="Company, role or skill" onChange={(event) => setQ(event.target.value)} /></label>
          <label><span>Role</span>
            <select value={role} onChange={(event) => setRole(event.target.value)}>
              <option value="">All roles</option>
              {roles.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
            </select>
          </label>
          <label><span>Sort</span>
            <select value={sort} onChange={(event) => setSort(event.target.value)}>
              <option value="recommend">Best match</option>
              <option value="deadline">Deadline</option>
              <option value="fit">Skill fit</option>
              <option value="new">Newest</option>
              <option value="company">Company</option>
            </select>
          </label>
          <label className="check inline"><input type="checkbox" checked={savedOnly} onChange={(event) => setSavedOnly(event.target.checked)} />Saved only</label>
          <label className="check inline"><input type="checkbox" checked={mine} onChange={(event) => setMine(event.target.checked)} />My imports</label>
        </div>
        <details className="advanced-filters">
          <summary>Advanced filters</summary>
          <div className="form-grid" style={{ marginTop: '.6rem' }}>
            <label><span>Location</span>
              <select value={location} onChange={(event) => filterLocation(event.target.value)}>
                <option value="">Anywhere</option>
                {(data?.filters.locations ?? []).map((item) => <option key={item}>{item}</option>)}
              </select>
            </label>
            <label><span>Work mode</span>
              <select value={workMode} onChange={(event) => setWorkMode(event.target.value)}>
                <option value="">Any</option>
                {(data?.filters.work_modes ?? MODES).map((item) => <option key={item} value={item}>{item}</option>)}
              </select>
            </label>
            <label><span>Stage</span>
              <select value={employment} onChange={(event) => setEmployment(event.target.value)}>
                <option value="">Any</option>
                {(data?.filters.employment_types ?? EMPLOYMENT).map((item) => <option key={item} value={item}>{item}</option>)}
              </select>
            </label>
            <label><span>Experience</span>
              <select value={experience} onChange={(event) => setExperience(event.target.value)}>
                <option value="">Any</option>
                {(data?.filters.experience ?? []).map((item) => <option key={item}>{item}</option>)}
              </select>
            </label>
            <label><span>Minimum match</span>
              <select value={minMatch} onChange={(event) => setMinMatch(Number(event.target.value))}>
                <option value={0}>Any</option>
                <option value={40}>40%+</option>
                <option value={60}>60%+</option>
                <option value={80}>80%+</option>
              </select>
            </label>
            <label><span>Deadline</span>
              <select value={deadlineDays} onChange={(event) => setDeadlineDays(Number(event.target.value))}>
                <option value={0}>Any</option>
                <option value={7}>Next 7 days</option>
                <option value={30}>Next 30 days</option>
              </select>
            </label>
          </div>
          <div className="tag-row" style={{ marginTop: '.65rem' }}>
            <label className="check inline"><input type="checkbox" checked={remote} onChange={(event) => setRemote(event.target.checked)} />Remote only</label>
            <label
              className="check inline"
              title={
                data?.live.enabled
                  ? 'Merge licensed live listings with the curated set.'
                  : 'Set JOBS_PROVIDER and JOBS_API_KEY to enable live listings.'
              }
            >
              <input
                type="checkbox"
                checked={includeLive}
                disabled={!data?.live.enabled}
                onChange={(event) => setIncludeLive(event.target.checked)}
              />
              Include live jobs
            </label>
            {data?.live.enabled && (
              <button className="quiet" disabled={busy} onClick={() => void refreshLive()}>Refresh live</button>
            )}
          </div>
        </details>
      </Panel>

      <Panel
        title="Import an opportunity"
        eyebrow="MANUAL · YOUR OWN SOURCE"
        actions={<button className="quiet" aria-expanded={importing} onClick={() => { setImporting(!importing); setPreview(null) }}>
          {importing ? 'Close form' : 'Add opportunity'}
        </button>}
      >
        {!importing && <p className="muted">Paste a job description you found yourself. PlacementPilot parses requirements with the same Phase 4 parser and never contacts the source URL.</p>}
        {importing && (
          <form onSubmit={preview ? saveImport : previewImport}>
            <div className="form-grid">
              <label><span>Company</span><input name="company" required maxLength={160} /></label>
              <label><span>Job title</span><input name="title" required maxLength={160} /></label>
              <label><span>Location</span><input name="location" maxLength={160} placeholder="Bengaluru or Remote" /></label>
              <label><span>Application URL</span><input name="url" placeholder="https://" maxLength={2000} /></label>
              <label><span>Deadline</span><input name="deadline" type="date" /></label>
              <label><span>Stage</span>
                <select name="employment_type" defaultValue="">
                  <option value="">Not specified</option>
                  {EMPLOYMENT.map((kind) => <option key={kind} value={kind}>{kind}</option>)}
                </select>
              </label>
              <label><span>Work mode</span>
                <select name="work_mode" defaultValue="">
                  <option value="">Not specified</option>
                  {MODES.map((mode) => <option key={mode} value={mode}>{mode}</option>)}
                </select>
              </label>
            </div>
            <label><span>Job description</span>
              <textarea name="description" required minLength={20} maxLength={100000} rows={7} onChange={() => setPreview(null)} />
            </label>
            <div className="button-row">
              <button disabled={busy}>{preview ? 'Save imported opportunity' : 'Preview requirements'}</button>
              {preview && <span className="pill good">Requirements ready to review</span>}
            </div>
            {preview && (
              <>
                <div className="compare">
                  <div><small>Required skills</small>
                    <textarea value={requiredDraft} onChange={(event) => setRequiredDraft(event.target.value)} rows={3} aria-label="Required skills" />
                  </div>
                  <div><small>Preferred skills</small>
                    <textarea value={preferredDraft} onChange={(event) => setPreferredDraft(event.target.value)} rows={3} aria-label="Preferred skills" />
                  </div>
                </div>
                {preview.review && preview.review.length > 0 && <p className="fine-print">Needs review · {preview.review.join(' · ')}</p>}
              </>
            )}
          </form>
        )}
      </Panel>

      {!data ? <Loading label="Scoring jobs…" /> : data.jobs.length === 0 ? (
        <Empty title="No jobs match these filters" action={<button className="quiet" onClick={() => {
          setQ(''); setRole(''); setLocation(''); setWorkMode(''); setEmployment('');
          setExperience(''); setMinMatch(0); setDeadlineDays(0); setSavedOnly(false);
          setMine(false); setRemote(false)
        }}>Clear filters</button>}>
          Try removing a filter or lowering the minimum match. Missing job details are shown as unknown, not as a mismatch.
        </Empty>
      ) : (
        <>
          <p className="result-count">
            {data.total} openings
            {data.synthetic_count ? ` · ${data.synthetic_count} sample` : ''}
            {data.imported_count ? ` · ${data.imported_count} imported` : ''}
            {data.live_count ? ` · ${data.live_count} live` : ''} · always verify on the official site
          </p>
          {data.duplicates && data.duplicates.length > 0 && <p className="fine-print">
            {data.duplicates.length} duplicate opportunity record(s) hidden by provider id, canonical URL or exact title/company/location/type.
          </p>}
          <div className="job-grid">
            {data.jobs.map((job) => {
              const [label, tone] = badge(job)
              return (
                <article className="job" key={job.id}>
                  <div className="job-head">
                    <div className="company-mark" aria-hidden="true">{job.company.slice(0, 1)}</div>
                    <div>
                      <h2>{job.title ?? job.role}</h2>
                      <p>{job.company} · {job.location}</p>
                    </div>
                    <Ring score={job.match.score} size={72} caption="match" />
                  </div>
                  <div className="tag-row">
                    <Tag tone={tone}>{label}</Tag>
                    <Tag tone="info">{job.employment_label ?? job.employment_type ?? 'Not specified'}</Tag>
                    <Tag>{job.work_mode ?? job.mode}</Tag>
                    <Tag>{job.experience}</Tag>
                    <Tag>{job.salary}</Tag>
                    {job.deadline && <Tag tone={job.deadline_bucket === 'this week' ? 'mid' : 'info'}>Deadline {when(new Date(job.deadline).getTime() / 1000)}</Tag>}
                    {job.live && job.posted && <Tag>Posted {when(new Date(job.posted).getTime() / 1000)}</Tag>}
                  </div>
                  <p className="muted">{job.description}</p>
                  <div className="skill-groups">
                    {job.match.matched.length > 0 && <p><strong>Proven:</strong> {job.match.matched.map((skill) => <Tag key={skill} tone="good">{skill}</Tag>)}</p>}
                    {job.match.missing_required.length > 0 && <p><strong>Missing required:</strong> {job.match.missing_required.map((skill) => <Tag key={skill} tone="low">{skill}</Tag>)}</p>}
                  </div>
                  <details>
                    <summary>Match &amp; eligibility details</summary>
                    <div className="stack-sm">
                      <p className="fine-print">
                        Required alignment {job.match.required_alignment ?? 'not stated'}% ·
                        {' '}Preferred alignment {job.match.preferred_alignment ?? 'not stated'}% ·
                        {' '}Evidence readiness {job.match.readiness ?? 'not calculated'}%
                      </p>
                      <p className="fine-print">
                        Location {job.match.location_match} · Stage {job.match.employment_match} ·
                        {' '}Eligibility {job.match.eligibility.status}
                      </p>
                      {job.match.eligibility.reasons[0] && <p className="fine-print">{job.match.eligibility.reasons[0]}</p>}
                      {job.match.partial.length > 0 && <p><strong>Partial:</strong> {job.match.partial.map((skill) => <Tag key={skill} tone="mid">{skill}</Tag>)}</p>}
                      {job.match.partial_required.length > 0 && <p><strong>Verify proficiency:</strong> {job.match.partial_required.join(", ")}</p>}
                      {job.match.missing_preferred.length > 0 && <p><strong>Missing preferred:</strong> {job.match.missing_preferred.map((skill) => <Tag key={skill} tone="mid">{skill}</Tag>)}</p>}
                      <p className="fine-print">Suitability is an evidence estimate, not a hiring probability.</p>
                    </div>
                  </details>
                  <div className="button-row job-actions">
                    {job.apply_url && <a className="button" href={job.apply_url} target="_blank" rel="noreferrer">{job.live ? 'Open listing' : 'Company careers'} ↗</a>}
                    <button className="quiet" disabled={busy} onClick={() => void analyze(job)}>Analyze job</button>
                    <button className="quiet" disabled={busy} onClick={() => void toggleSave(job)}>{job.saved ? 'Saved ✓' : 'Save'}</button>
                    {tracked[job.id] ? (
                      <button className="quiet" onClick={() => go('Tracker')}>In tracker →</button>
                    ) : (
                      <button className="quiet" disabled={busy} onClick={() => void track(job)}>Add to tracker</button>
                    )}
                    {job.provider === 'manual' && <button className="link danger" disabled={busy} onClick={() => void removeImport(job)}>Remove import</button>}
                  </div>
                </article>
              )
            })}
          </div>
        </>
      )}
    </div>
  )
}
