import { useEffect, useState, type FormEvent } from 'react'
import type { Application, Job, JobPreferences, JobsResponse, Role, Tracker } from '../api'
import { api, when } from '../api'
import { Empty, ErrorNote, Loading, Panel, Ring, Tag } from '../components'
import '../jobs.css'

type Preview = {
  required: string[]
  preferred: string[]
  responsibilities: string[]
  eligibility: string[]
  deadlines: string[]
  review?: string[]
}

const EMPLOYMENT = ['internship', 'graduate', 'fresher', 'entry-level', 'full-time', 'part-time', 'contract']
const EMPLOYMENT_NAMES: Record<string, string> = {
  internship: 'Internship',
  graduate: 'Graduate',
  fresher: 'Fresher',
  'entry-level': 'Entry level',
  'full-time': 'Full time',
  'part-time': 'Part time',
  contract: 'Contract',
}
const MODES = ['remote', 'hybrid', 'onsite']

function badge(job: Job) {
  if (job.verification === 'synthetic') return ['Sample', 'info'] as const
  if (job.provider === 'manual') return ['Imported', 'mid'] as const
  if (job.is_stale) return [`Cached · ${job.source || 'Live'}`, 'mid'] as const
  if (job.provider === 'greenhouse' || job.provider === 'lever' || job.provider === 'ashby') {
    return [job.source || job.provider, 'good'] as const
  }
  return [job.source || 'Live listing', 'good'] as const
}

function eligibilityBadge(status: string) {
  if (status === 'meets') return ['Meets eligibility', 'good'] as const
  if (status === 'fails') return ['Does not meet', 'low'] as const
  if (status === 'check') return ['Check eligibility', 'mid'] as const
  return ['Eligibility unknown', 'info'] as const
}

function statusBadge(status?: string) {
  if (status === 'expired') return ['Expired', 'low'] as const
  if (status === 'withdrawn') return ['Withdrawn', 'low'] as const
  if (status === 'closed') return ['Closed', 'low'] as const
  return null
}

function formatSalary(salary?: string) {
  if (!salary || salary === 'Not disclosed') return 'Salary not disclosed'
  return salary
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
  const [remoteScope, setRemoteScope] = useState('')
  const [minMatch, setMinMatch] = useState(0)
  const [deadlineDays, setDeadlineDays] = useState(0)
  const [savedOnly, setSavedOnly] = useState(false)
  const [mine, setMine] = useState(false)
  const [remote, setRemote] = useState(false)
  const [includeClosed, setIncludeClosed] = useState(false)
  const [sourceKind, setSourceKind] = useState('')
  const [sort, setSort] = useState('recommend')
  const [includeLive, setIncludeLive] = useState(false)
  const [refreshNonce, setRefreshNonce] = useState(0)
  const [tracked, setTracked] = useState<Record<string, Application>>({})
  const [prefs, setPrefs] = useState<JobPreferences | null>(null)
  const [prefLocations, setPrefLocations] = useState('')
  const [prefModes, setPrefModes] = useState<string[]>([])
  const [prefEmployment, setPrefEmployment] = useState<string[]>([])
  const [prefRemote, setPrefRemote] = useState(true)
  const [showPrefs, setShowPrefs] = useState(false)
  const [showAdvanced, setShowAdvanced] = useState(false)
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
    if (remoteScope) params.set('remote_scope', remoteScope)
    if (minMatch) params.set('min_match', String(minMatch))
    if (deadlineDays) params.set('deadline_days', String(deadlineDays))
    if (savedOnly) params.set('saved_only', 'true')
    if (mine) params.set('mine', 'true')
    if (remote) params.set('remote', 'true')
    if (includeLive) params.set('live', 'true')
    if (sourceKind) params.set('source_kind', sourceKind)
    if (includeClosed) params.set('include_closed', 'true')
    params.set('sort', sort)
    setBusy(true)
    api<JobsResponse>('jobs?' + params.toString())
      .then((value) => live && setData(value))
      .catch((err: Error) => live && setError(err.message))
      .finally(() => live && setBusy(false))
    return () => {
      live = false
    }
  }, [q, role, location, workMode, employment, experience, remoteScope, minMatch, deadlineDays,
      savedOnly, mine, remote, includeClosed, sourceKind, sort, includeLive, refreshNonce])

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
      const value = await api<{
        fetched: number
        provider?: string
        providers?: string[]
        errors?: { provider: string; message: string }[]
      }>('jobs/refresh', 'POST', {
        role_id: role || roleId || 'software-engineer',
        location,
      })
      setIncludeLive(true)
      setRefreshNonce((current) => current + 1)
      const activeList = value.providers?.length ? value.providers.join(', ') : (value.provider ?? 'provider')
      const warn = value.errors?.length ? ` (${value.errors.map((e) => `${e.provider}: ${e.message}`).join('; ')})` : ''
      setNote(
        value.fetched
          ? `Imported ${value.fetched} live job(s) from ${activeList}.${warn} Always apply on the official site.`
          : `No new listings returned; cached and curated jobs remain available.${warn}`,
      )
    })
  }

  function track(job: Job) {
    return act(async () => {
      const application = await api<Application>('tracker', 'POST', { job_id: job.id, status: 'saved' })
      setTracked((current) => ({ ...current, [job.id]: application }))
      onTracked()
      setNote(`${job.company} added to your tracker. Update status to Applied after submitting on their site.`)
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
      setNote('Imported job removed.')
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
      setShowPrefs(false)
      setRefreshNonce((current) => current + 1)
      setNote('Search preferences saved.')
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
      setNote('Skills extracted. Review them before saving.')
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
        ? 'This job was already imported; showing the existing record.'
        : 'Job imported and matched against your profile.')
    })
  }

  const filterLocation = (name: string) => setLocation(name)

  return (
    <div className="stack jobs-page">
      <header className="page-head jobs-head">
        <div>
          <p className="eyebrow">JOBS</p>
          <h1>Matched openings</h1>
          <p className="lede">Ranked by your verified resume skills. Apply on the employer's official site.</p>
        </div>
        <div className="jobs-head-meta">
          <Tag tone={data?.live.enabled ? 'good' : 'info'}>
            {data?.live.enabled
              ? `Live: ${data.live.provider}${data.live.board ? ` (${data.live.board})` : ''}`
              : 'Offline · Curated & imported'}
          </Tag>
          {data?.live.last_refreshed && (
            <span className="jobs-freshness">Refreshed {when(data.live.last_refreshed)}</span>
          )}
          {data?.live.stale && <Tag tone="mid">Cache stale</Tag>}
          {data?.live.enabled && (
            <button className="quiet" disabled={busy} onClick={() => void refreshLive()}>
              Refresh live
            </button>
          )}
          <button className="quiet" onClick={() => go('Tracker')}>Open tracker</button>
        </div>
      </header>

      <ErrorNote error={error} />
      {(note || busy) && <p className="status">{busy ? 'Refreshing matches…' : note}</p>}

      <Panel className="stack-sm jobs-controls">
        <div className="jobs-filters-row">
          <label className="jobs-search-field"><span>Search</span>
            <input value={q} placeholder="Company, role or skill" onChange={(event) => setQ(event.target.value)} />
          </label>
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
          <div className="jobs-quick-checks">
            <label className="check inline"><input type="checkbox" checked={savedOnly} onChange={(event) => setSavedOnly(event.target.checked)} />Saved only</label>
            <label className="check inline"><input type="checkbox" checked={mine} onChange={(event) => setMine(event.target.checked)} />My imports</label>
          </div>
        </div>

        <div className="jobs-toolbar-actions">
          <div className="jobs-toolbar-toggles">
            <button
              type="button"
              className="quiet"
              aria-expanded={showAdvanced}
              onClick={() => setShowAdvanced((v) => !v)}
            >
              {showAdvanced ? 'Hide filters' : 'More filters'}
            </button>
            <button
              type="button"
              className="quiet"
              aria-expanded={showPrefs}
              onClick={() => setShowPrefs((v) => !v)}
            >
              {showPrefs ? 'Close preferences' : 'Preferences'}
            </button>
            <button
              type="button"
              className="quiet"
              aria-expanded={importing}
              onClick={() => { setImporting((v) => !v); setPreview(null) }}
            >
              {importing ? 'Close import' : 'Add opportunity'}
            </button>
            <button
              type="button"
              className="quiet"
              onClick={() => { setLocation('Bengaluru'); setEmployment('internship'); setWorkMode(''); setRemoteScope(''); setRole('') }}
            >
              Bengaluru internships
            </button>
            <button
              type="button"
              className="quiet"
              onClick={() => { setRemoteScope('india'); setWorkMode('remote'); setLocation(''); setEmployment('') }}
            >
              Remote India
            </button>
          </div>
          {prefs && (prefs.locations.length > 0 || prefs.work_modes.length > 0) && (
            <small className="jobs-freshness">
              Preferred: {prefs.locations.join(', ') || 'Any location'} · Remote {prefs.include_remote ? 'included' : 'excluded'}
            </small>
          )}
        </div>

        {showAdvanced && (
          <div className="jobs-inline-panel stack-sm">
            <div className="form-grid">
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
              <label><span>Remote eligibility</span>
                <select value={remoteScope} onChange={(event) => setRemoteScope(event.target.value)}>
                  <option value="">Any</option>
                  <option value="india">India-eligible remote</option>
                  <option value="unknown">Country not stated</option>
                  <option value="restricted">Non-India restricted</option>
                </select>
              </label>
              <label><span>Stage</span>
                <select value={employment} onChange={(event) => setEmployment(event.target.value)}>
                  <option value="">Any</option>
                  {(data?.filters.employment_types ?? EMPLOYMENT).map((item) => (
                    <option key={item} value={item}>{EMPLOYMENT_NAMES[item] ?? item}</option>
                  ))}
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
              <label><span>Source</span>
                <select value={sourceKind} onChange={(event) => setSourceKind(event.target.value)}>
                  <option value="">All sources</option>
                  <option value="live">Live (fresh)</option>
                  <option value="cached">Cached live</option>
                  <option value="sample">Sample</option>
                  <option value="imported">Imported</option>
                  <option value="expired">Expired / closed</option>
                </select>
              </label>
            </div>
            <div className="tag-row">
              <label className="check inline"><input type="checkbox" checked={remote} onChange={(event) => setRemote(event.target.checked)} />Remote only</label>
              <label className="check inline"><input type="checkbox" checked={includeClosed} onChange={(event) => setIncludeClosed(event.target.checked)} />Show expired / closed</label>
              <label
                className="check inline"
                title={
                  data?.live.enabled
                    ? 'Include live listings from the configured provider.'
                    : 'Configure a job provider in .env to enable live listings.'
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
            </div>
          </div>
        )}

        {showPrefs && (
          <div className="jobs-inline-panel stack-sm">
            <div className="form-grid">
              <label><span>Preferred locations (Bengaluru &amp; Bangalore matched together)</span>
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
                )} />{EMPLOYMENT_NAMES[kind] ?? kind}
              </label>)}
              <label className="check inline"><input type="checkbox" checked={prefRemote} onChange={(event) => setPrefRemote(event.target.checked)} />Include remote</label>
            </div>
            <div className="button-row">
              <button disabled={busy} onClick={() => void savePreferences()}>Save preferences</button>
            </div>
          </div>
        )}

        {importing && (
          <form className="jobs-inline-panel stack-sm" onSubmit={preview ? saveImport : previewImport}>
            <p className="muted">Paste a job description you found yourself. PlacementPilot extracts required and preferred skills locally without contacting the source URL.</p>
            <div className="form-grid">
              <label><span>Company</span><input name="company" required maxLength={160} /></label>
              <label><span>Job title</span><input name="title" required maxLength={160} /></label>
              <label><span>Location</span><input name="location" maxLength={160} placeholder="Bengaluru or Remote" /></label>
              <label><span>Application URL</span><input name="url" placeholder="https://" maxLength={2000} /></label>
              <label><span>Deadline</span><input name="deadline" type="date" /></label>
              <label><span>Stage</span>
                <select name="employment_type" defaultValue="">
                  <option value="">Not specified</option>
                  {EMPLOYMENT.map((kind) => <option key={kind} value={kind}>{EMPLOYMENT_NAMES[kind] ?? kind}</option>)}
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
              <textarea name="description" required minLength={20} maxLength={100000} rows={5} onChange={() => setPreview(null)} />
            </label>
            <div className="button-row">
              <button disabled={busy}>{preview ? 'Save imported opportunity' : 'Preview requirements'}</button>
              {preview && <span className="pill good">Skills ready to review</span>}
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
          setExperience(''); setRemoteScope(''); setMinMatch(0); setDeadlineDays(0);
          setSavedOnly(false); setMine(false); setRemote(false); setIncludeClosed(false); setSourceKind('')
        }}>Clear filters</button>}>
          Try clearing a filter or lowering the minimum match. Missing job details are shown as unknown, never as a mismatch.
        </Empty>
      ) : (
        <>
          <div className="jobs-summary-bar">
            <span>
              <strong>{data.total} openings</strong>
              {data.synthetic_count ? ` · ${data.synthetic_count} sample` : ''}
              {data.imported_count ? ` · ${data.imported_count} imported` : ''}
              {data.live_count ? ` · ${data.live_count} live` : ''}
            </span>
            {data.duplicates && data.duplicates.length > 0 && (
              <span>{data.duplicates.length} duplicate {data.duplicates.length === 1 ? 'job' : 'jobs'} hidden</span>
            )}
          </div>
          <div className="job-grid">
            {data.jobs.map((job) => {
              const [label, tone] = badge(job)
              const [eligLabel, eligTone] = eligibilityBadge(job.match.eligibility.status)
              const closedTag = statusBadge(job.status)
              const remoteElig = job.remote_eligibility ?? job.match.remote_eligibility
              return (
                <article className="job jobs-card" key={job.id}>
                  <div className="job-head">
                    <div className="company-mark" aria-hidden="true">{job.company.slice(0, 1)}</div>
                    <div>
                      <h2>{job.title ?? job.role}</h2>
                      <p>{job.company} · {job.location}</p>
                    </div>
                    <Ring score={job.match.score} size={68} caption="match" />
                  </div>
                  <div className="tag-row">
                    <Tag tone={tone}>{label}</Tag>
                    {closedTag && <Tag tone={closedTag[1]}>{closedTag[0]}</Tag>}
                    <Tag tone="info">{job.employment_label ?? job.employment_type ?? 'Not specified'}</Tag>
                    <Tag>{job.work_mode ?? job.mode}</Tag>
                    <Tag>{job.experience}</Tag>
                    <Tag>{formatSalary(job.salary)}</Tag>
                    {job.deadline && <Tag tone={job.deadline_bucket === 'this week' ? 'mid' : 'info'}>Deadline {when(new Date(job.deadline).getTime() / 1000)}</Tag>}
                    {job.live && job.posted && <Tag>Posted {when(new Date(job.posted).getTime() / 1000)}</Tag>}
                  </div>
                  <div className="jobs-eligibility-strip">
                    <span className="jobs-eligibility-label">Eligibility:</span>
                    <Tag tone={eligTone}>{eligLabel}</Tag>
                    {job.work_mode === 'remote' && remoteElig && (
                      <Tag tone={remoteElig.scope === 'india' ? 'good' : remoteElig.scope === 'restricted' ? 'low' : 'info'}>
                        {remoteElig.label}
                      </Tag>
                    )}
                  </div>
                  <p className="muted">{job.description}</p>
                  <div className="skill-groups">
                    {job.match.matched.length > 0 && <p><strong>Proven:</strong> {job.match.matched.map((skill) => <Tag key={skill} tone="good">{skill}</Tag>)}</p>}
                    {job.match.missing_required.length > 0 && <p><strong>Missing required:</strong> {job.match.missing_required.map((skill) => <Tag key={skill} tone="low">{skill}</Tag>)}</p>}
                  </div>
                  <details>
                    <summary>Match explanation, eligibility &amp; preparation</summary>
                    <div className="stack-sm">
                      <div className="jobs-breakdown-grid">
                        <div className="jobs-breakdown-item">
                          <span>Required skills (50%)</span>
                          <strong>{job.match.required_alignment ?? 'Not stated'}{job.match.required_alignment !== null ? '%' : ''}</strong>
                        </div>
                        <div className="jobs-breakdown-item">
                          <span>Preferred skills (20%)</span>
                          <strong>{job.match.preferred_alignment ?? 'Not stated'}{job.match.preferred_alignment !== null ? '%' : ''}</strong>
                        </div>
                        <div className="jobs-breakdown-item">
                          <span>Role readiness (20%)</span>
                          <strong>{job.match.readiness ?? 'Not stated'}{job.match.readiness !== null ? '%' : ''}</strong>
                        </div>
                        <div className="jobs-breakdown-item">
                          <span>Career relevance (10%)</span>
                          <strong>{job.match.career_relevance ?? 'Not stated'}{job.match.career_relevance !== null ? '%' : ''}</strong>
                        </div>
                      </div>
                      {job.match.eligibility.reasons[0] && <p className="fine-print">{job.match.eligibility.reasons[0]}</p>}
                      {job.match.partial.length > 0 && <p><strong>Partial:</strong> {job.match.partial.map((skill) => <Tag key={skill} tone="mid">{skill}</Tag>)}</p>}
                      {job.match.partial_required.length > 0 && <p><strong>Verify proficiency:</strong> {job.match.partial_required.join(', ')}</p>}
                      {job.match.missing_preferred.length > 0 && <p><strong>Missing preferred:</strong> {job.match.missing_preferred.map((skill) => <Tag key={skill} tone="mid">{skill}</Tag>)}</p>}
                      {job.match.prep_activities && job.match.prep_activities.length > 0 && (
                        <div>
                          <strong>Recommended preparation:</strong>
                          <ul className="jobs-prep-list">
                            {job.match.prep_activities.map((actItem) => (
                              <li className="jobs-prep-item" key={actItem.skill}>
                                <div className="jobs-prep-info">
                                  <span className="jobs-prep-title">{actItem.skill}: {actItem.title}</span>
                                  <span className="jobs-prep-meta">{actItem.reason} · {actItem.platform} · ~{actItem.hours}h</span>
                                </div>
                                <div className="jobs-prep-actions">
                                  {actItem.url ? (
                                    <a className="button quiet" href={actItem.url} target="_blank" rel="noreferrer noopener">Resource ↗</a>
                                  ) : (
                                    <button type="button" className="quiet" onClick={() => go('Prepare')}>Open Prepare</button>
                                  )}
                                </div>
                              </li>
                            ))}
                          </ul>
                        </div>
                      )}
                      <p className="fine-print">Match score is an evidence estimate, not a hiring probability.</p>
                    </div>
                  </details>
                  <div className="button-row job-actions">
                    {job.apply_url && <a className="button" href={job.apply_url} target="_blank" rel="noreferrer noopener">{job.live ? 'Apply on official site' : 'Company careers'} ↗</a>}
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
