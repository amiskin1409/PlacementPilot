import { useEffect, useState } from 'react'
import type { Application, Job, JobsResponse, Role, Tracker } from '../api'
import { api, when } from '../api'
import { Empty, ErrorNote, Loading, Panel, Ring, Tag } from '../components'

export default function JobsPage({
  roles,
  roleId,
  go,
  onTracked,
}: {
  roles: Role[]
  roleId: string
  go: (page: string) => void
  onTracked: () => void
}) {
  const [data, setData] = useState<JobsResponse | null>(null)
  const [error, setError] = useState('')
  const [note, setNote] = useState('')
  const [busy, setBusy] = useState(false)
  const [q, setQ] = useState('')
  const [role, setRole] = useState(roleId)
  const [location, setLocation] = useState('')
  const [mode, setMode] = useState('')
  const [experience, setExperience] = useState('')
  const [minFit, setMinFit] = useState(0)
  const [savedOnly, setSavedOnly] = useState(false)
  const [sort, setSort] = useState('fit')
  const [tracked, setTracked] = useState<Record<string, Application>>({})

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
  }, [])

  useEffect(() => {
    let live = true
    const params = new URLSearchParams()
    if (q) params.set('q', q)
    if (role) params.set('role', role)
    if (location) params.set('location', location)
    if (mode) params.set('mode', mode)
    if (experience) params.set('experience', experience)
    if (minFit) params.set('min_fit', String(minFit))
    if (savedOnly) params.set('saved_only', 'true')
    params.set('sort', sort)
    setBusy(true)
    api<JobsResponse>('jobs?' + params.toString())
      .then((value) => live && setData(value))
      .catch((err: Error) => live && setError(err.message))
      .finally(() => live && setBusy(false))
    return () => {
      live = false
    }
  }, [q, role, location, mode, experience, minFit, savedOnly, sort])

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
      setNote(value.saved ? `${job.role} saved.` : `${job.role} removed from saved jobs.`)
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

  return (
    <div className="stack">
      <header className="page-head">
        <div>
          <p className="eyebrow">JOBS</p>
          <h1>Matched openings</h1>
          <p className="lede">Ranked by evidence in your profile. Apply on the company's official page — PlacementPilot never auto-submits.</p>
        </div>
        <button className="quiet" onClick={() => go('Tracker')}>Open tracker</button>
      </header>

      <ErrorNote error={error} />
      {(note || busy) && <p className="status">{busy ? 'Refreshing matches…' : note}</p>}

      <Panel className="filters">
        <label className="search"><span>Search</span><input value={q} placeholder="Company, role or skill" onChange={(event) => setQ(event.target.value)} /></label>
        <label><span>Role</span>
          <select value={role} onChange={(event) => setRole(event.target.value)}>
            <option value="">All roles</option>
            {roles.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
          </select>
        </label>
        <label><span>Location</span>
          <select value={location} onChange={(event) => setLocation(event.target.value)}>
            <option value="">Anywhere</option>
            {(data?.filters.locations ?? []).map((item) => <option key={item}>{item}</option>)}
          </select>
        </label>
        <label><span>Mode</span>
          <select value={mode} onChange={(event) => setMode(event.target.value)}>
            <option value="">Any</option>
            {(data?.filters.modes ?? []).map((item) => <option key={item}>{item}</option>)}
          </select>
        </label>
        <label><span>Experience</span>
          <select value={experience} onChange={(event) => setExperience(event.target.value)}>
            <option value="">Any</option>
            {(data?.filters.experience ?? []).map((item) => <option key={item}>{item}</option>)}
          </select>
        </label>
        <label><span>Minimum fit</span>
          <select value={minFit} onChange={(event) => setMinFit(Number(event.target.value))}>
            <option value={0}>Any</option>
            <option value={40}>40%+</option>
            <option value={60}>60%+</option>
            <option value={80}>80%+</option>
          </select>
        </label>
        <label><span>Sort</span>
          <select value={sort} onChange={(event) => setSort(event.target.value)}>
            <option value="fit">Best fit</option>
            <option value="new">Newest</option>
          </select>
        </label>
        <label className="check inline"><input type="checkbox" checked={savedOnly} onChange={(event) => setSavedOnly(event.target.checked)} />Saved only</label>
      </Panel>

      {!data ? <Loading label="Scoring jobs…" /> : data.jobs.length === 0 ? (
        <Empty title="No jobs match these filters" action={<button className="quiet" onClick={() => { setQ(''); setRole(''); setLocation(''); setMode(''); setExperience(''); setMinFit(0); setSavedOnly(false) }}>Clear filters</button>}>
          Try removing a filter or lowering the minimum fit.
        </Empty>
      ) : (
        <>
          <p className="result-count">{data.total} opening(s) · demo dataset with official career links</p>
          <div className="job-grid">
            {data.jobs.map((job) => (
              <article className="job" key={job.id}>
                <div className="job-head">
                  <div className="company-mark" aria-hidden="true">{job.company.slice(0, 1)}</div>
                  <div>
                    <h2>{job.role}</h2>
                    <p>{job.company} · {job.location}</p>
                  </div>
                  <Ring score={job.match.fit} size={72} caption="fit" />
                </div>
                <div className="tag-row">
                  <Tag tone="info">{job.mode}</Tag>
                  <Tag>{job.experience}</Tag>
                  <Tag>{job.salary}</Tag>
                  <Tag>Posted {when(new Date(job.posted).getTime() / 1000)}</Tag>
                </div>
                <p className="muted">{job.description}</p>
                <div className="skill-groups">
                  {job.match.matched.length > 0 && <p><strong>Proven:</strong> {job.match.matched.map((skill) => <Tag key={skill} tone="good">{skill}</Tag>)}</p>}
                  {job.match.partial.length > 0 && <p><strong>Partial:</strong> {job.match.partial.map((skill) => <Tag key={skill} tone="mid">{skill}</Tag>)}</p>}
                  {job.match.missing.length > 0 && <p><strong>Missing:</strong> {job.match.missing.map((skill) => <Tag key={skill} tone="low">{skill}</Tag>)}</p>}
                </div>
                <div className="button-row job-actions">
                  <a className="button" href={job.apply_url} target="_blank" rel="noreferrer">Apply on official site ↗</a>
                  <button className="quiet" disabled={busy} onClick={() => void toggleSave(job)}>{job.saved ? 'Saved ✓' : 'Save'}</button>
                  {tracked[job.id] ? (
                    <button className="quiet" onClick={() => go('Tracker')}>In tracker →</button>
                  ) : (
                    <button className="quiet" disabled={busy} onClick={() => void track(job)}>Add to tracker</button>
                  )}
                </div>
              </article>
            ))}
          </div>
        </>
      )}
    </div>
  )
}
