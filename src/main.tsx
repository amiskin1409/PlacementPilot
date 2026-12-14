import { useCallback, useEffect, useRef, useState, type FormEvent, type TouchEvent } from 'react'
import { createRoot } from 'react-dom/client'
import type { Role, Workspace } from './api'
import { api } from './api'
import { Empty } from './components'
import './style.css'
import AnalysisPage from './pages/Analysis'
import DashboardPage from './pages/Dashboard'
import InterviewPage from './pages/Interview'
import JobsPage from './pages/Jobs'
import PracticePage from './pages/Practice'
import PreparePage from './pages/Prepare'
import RoadmapPage from './pages/Roadmap'
import TrackerPage from './pages/Tracker'

type Page = 'Dashboard' | 'Prepare' | 'Analysis' | 'Roadmap' | 'Practice' | 'Interview' | 'Jobs' | 'Tracker'

const PAGES: Page[] = ['Dashboard', 'Prepare', 'Analysis', 'Roadmap', 'Practice', 'Interview', 'Jobs', 'Tracker']

const NAV: { group: string; items: { page: Page; label: string; icon: string }[] }[] = [
  { group: 'Overview', items: [{ page: 'Dashboard', label: 'Dashboard', icon: '◈' }] },
  {
    group: 'Prepare',
    items: [
      { page: 'Prepare', label: 'Prepare', icon: '▤' },
      { page: 'Analysis', label: 'Analysis', icon: '◍' },
      { page: 'Roadmap', label: 'Roadmap', icon: '⌁' },
    ],
  },
  {
    group: 'Practise',
    items: [
      { page: 'Practice', label: 'Practice library', icon: '⏱' },
      { page: 'Interview', label: 'Live interview', icon: '◉' },
    ],
  },
  {
    group: 'Apply',
    items: [
      { page: 'Jobs', label: 'Matched jobs', icon: '▦' },
      { page: 'Tracker', label: 'Tracker', icon: '☷' },
    ],
  },
]

function Brand() {
  return <div className="brand"><span aria-hidden="true">↗</span> PlacementPilot</div>
}

function Auth({ onReady }: { onReady: (workspace: Workspace) => void }) {
  const [register, setRegister] = useState(() => !localStorage.getItem('pp_returning'))
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function submit(event: FormEvent) {
    event.preventDefault()
    if (busy) return
    setBusy(true)
    setError('')
    try {
      await api('auth/' + (register ? 'register' : 'login'), 'POST', { email, password })
      localStorage.setItem('pp_returning', '1')
      onReady(await api<Workspace>('workspace'))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not sign in.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="auth">
      <section className="auth-intro">
        <Brand />
        <div className="auth-copy">
          <h1>Your placement<br />workspace.</h1>
          <p>Start with your résumé. Pick a role, practise the skills it needs and keep track of your applications.</p>
        </div>
        <img className="auth-art" src="/illustrations/auth-hero.svg" alt="" aria-hidden="true" />
      </section>
      <form className="auth-form" onSubmit={submit}>
        <p className="eyebrow">STUDENT WORKSPACE</p>
        <h2>{register ? 'Create your account' : 'Welcome back'}</h2>
        <label><span>Email</span><input type="email" autoComplete="email" required value={email} onChange={(event) => setEmail(event.target.value)} /></label>
        <label><span>Password</span><input type="password" minLength={10} maxLength={128} required autoComplete={register ? 'new-password' : 'current-password'} value={password} onChange={(event) => setPassword(event.target.value)} /></label>
        {register && <small>Use at least 10 characters.</small>}
        {error && <p className="error" role="alert">{error}</p>}
        <button disabled={busy}>{busy ? 'Please wait…' : register ? 'Create account' : 'Sign in'}</button>
        <button type="button" disabled={busy} className="quiet" onClick={() => { setRegister(!register); setError('') }}>
          {register ? 'Use an existing account' : 'Create an account'}
        </button>
      </form>
    </div>
  )
}

function App() {
  const [workspace, setWorkspace] = useState<Workspace | null>(null)
  const [roles, setRoles] = useState<Role[]>([])
  const [practiceTopic,setPracticeTopic] = useState('')
  const [roleId, setRoleId] = useState(() => localStorage.getItem('pp_role') ?? 'software-engineer')
  const [prepareEntry, setPrepareEntry] = useState<'resume' | 'target'>('target')
  const [page, setPage] = useState<Page>('Dashboard')
  const [analysisId, setAnalysisId] = useState<string | null>(() => localStorage.getItem('pp_analysis'))
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [refresh, setRefresh] = useState(0)
  const [menu, setMenu] = useState(false)
  const edge = useRef<{ x: number; y: number } | null>(null)
  const content = useRef<HTMLElement>(null)
  const lastPage = useRef<Page | null>(null)

  const bump = useCallback(() => setRefresh((value) => value + 1), [])

  const loadRoles = useCallback(async () => {
    const list = await api<Role[]>('roles')
    setRoles(list)
    if (!list.some((role) => role.id === roleId) && list[0]) setRoleId(list[0].id)
  }, [roleId])

  function init(next: Workspace) {
    setWorkspace(next)
    setPage(next.profile.raw ? 'Dashboard' : 'Prepare')
    setAnalysisId(next.items.find(item => item.id === analysisId)?.id ?? next.items[0]?.id ?? null)

  }

  useEffect(() => {
    let live = true
    api<Workspace>('workspace')
      .then((value) => {
        if (!live) return
        init(value)
        void loadRoles().catch((err: Error) => setError(err.message))
      })
      .catch((err: Error) => {
        if (!live) return
        if (!err.message.toLowerCase().includes('sign in')) setError(err.message)
      })
      .finally(() => live && setLoading(false))
    return () => {
      live = false
    }
  }, [])

  useEffect(() => {
    if (roleId) localStorage.setItem('pp_role', roleId)
  }, [roleId])

  useEffect(() => {
    document.title = workspace ? page + ' · PlacementPilot' : 'PlacementPilot'
    if (!workspace) return
    window.scrollTo(0, 0)
    if (lastPage.current && lastPage.current !== page) content.current?.focus({ preventScroll: true })
    lastPage.current = page
  }, [page, workspace])

  useEffect(() => {
    if (analysisId) localStorage.setItem('pp_analysis', analysisId)
    else localStorage.removeItem('pp_analysis')
  }, [analysisId])

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setMenu(false)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

  function edgeStart(event: TouchEvent<HTMLDivElement>) {
    const touch = event.touches[0]
    if (touch && touch.clientX < 26) edge.current = { x: touch.clientX, y: touch.clientY }
  }

  function edgeEnd(event: TouchEvent<HTMLDivElement>) {
    const start = edge.current
    edge.current = null
    const touch = event.changedTouches[0]
    if (!start || !touch) return
    if (touch.clientX - start.x > 55 && Math.abs(touch.clientY - start.y) < 50) setMenu(true)
  }

  async function reloadWorkspace() {
    const next = await api<Workspace>('workspace')
    setWorkspace(next)
  }

  function go(next: string) {
    setPracticeTopic('')
    if (next === 'Profile' || next === 'Prepare') {
      setPrepareEntry(next === 'Profile' ? 'resume' : 'target')
      next = 'Prepare'
    }
    if (!PAGES.includes(next as Page)) return
    setPage(next as Page)
    setMenu(false)
  }

  function openAnalysis(id: string, destination: 'Analysis' | 'Roadmap' = 'Analysis') {
    setAnalysisId(id)
    setPage(destination)
    setMenu(false)
  }

  function changeRole(id: string) {
    setRoleId(id)
    bump()
  }

  const [deletionPassword, setDeletionPassword] = useState('')
  const [deletionError, setDeletionError] = useState('')
  async function deleteAccount() {
    try {
      await api('account', 'DELETE', {password: deletionPassword})
      resetSession()
    } catch (err) {
      setDeletionError(err instanceof Error ? err.message : 'Account deletion failed.')
    }
  }

  async function signOut() {
    try {
      await api('logout', 'POST')
    } catch {
      setError('Sign-out failed. Check the connection and try again.')
      return
    }
    resetSession()
  }

  function resetSession() {
    setDeletionPassword('')
    setDeletionError('')
    setError('')
    setMenu(false)
    setWorkspace(null)
    setRoles([])
    setAnalysisId(null)
    setPage('Dashboard')
    localStorage.removeItem('pp_analysis')
    localStorage.removeItem('pp_attempt')
    localStorage.removeItem('pp_answers')
  }

  if (loading) return <main className="boot" role="status" aria-live="polite" aria-busy="true"><span className="spinner" aria-hidden="true" />Opening PlacementPilot…</main>
  if (!workspace) return <Auth onReady={(value) => { init(value); void loadRoles().catch((err: Error) => setError(err.message)); setLoading(false) }} />

  const role = roles.find((item) => item.id === roleId)

  return (
    <div className={`shell ${menu ? 'menu-open' : ''}`}>
      <a className="skip-link" href="#main-content">Skip to content</a>
      <aside className="sidebar">
        <Brand />
        <nav aria-label="Primary" id="primary-nav">
          {NAV.map((group) => (
            <div className="nav-group" key={group.group}>
              <p className="eyebrow">{group.group}</p>
              {group.items.map((item) => {
                return (
                  <button
                    key={item.page}
                    className={page === item.page ? 'nav-item active' : 'nav-item'}
                    title={item.label}
                    aria-current={page === item.page ? 'page' : undefined}
                    onClick={() => go(item.page)}
                  >
                    <span aria-hidden="true">{item.icon}</span>{item.label}
                  </button>
                )
              })}
            </div>
          ))}
        </nav>
        <div className="sidebar-foot">
          <label className="role-picker">
            <span>Target role</span>
            <select value={roleId} onChange={(event) => changeRole(event.target.value)}>
              {roles.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
            </select>
          </label>
          <small>{workspace.email}</small>
          <button className="quiet" onClick={() => void signOut()}>Sign out</button>
          <details>
            <summary>Delete account</summary>
            <p>Permanently delete your résumé, analyses and preparation history.</p>
            <label>Current password<input type="password" autoComplete="current-password" value={deletionPassword}
              onChange={event => setDeletionPassword(event.target.value)} /></label>
            <button disabled={!deletionPassword} onClick={() => void deleteAccount()}>Permanently delete my account</button>
            {deletionError && <p role="alert">{deletionError}</p>}
          </details>
        </div>
      </aside>

      {menu && <button className="nav-backdrop" aria-label="Close navigation" onClick={() => setMenu(false)} />}

      <div className="main" onTouchStart={edgeStart} onTouchEnd={edgeEnd}>
        <header className="topbar">
          <button
            className="menu-button"
            aria-label={menu ? 'Close navigation' : 'Open navigation'}
            aria-expanded={menu}
            aria-controls="primary-nav"
            onClick={() => setMenu(!menu)}
          >{menu ? '✕' : '☰'}</button>
          <div className="topbar-context">
            <small>{role?.name ?? 'Choose a role'}</small>
            <strong>{page}</strong>
          </div>
          <div className="topbar-actions">
            <button className="quiet" onClick={() => go('Practice')}>⚡ Quick test</button>
            <button onClick={() => go('Prepare')}>＋ New target</button>
          </div>
        </header>

        <main className="content" id="main-content" ref={content} tabIndex={-1}>
          {error && <p className="error" role="alert">{error}</p>}

          <div className="page-enter" key={`${page}:${analysisId ?? ''}`}>
            {page === 'Dashboard' && (
              <DashboardPage refresh={refresh} go={go} openAnalysis={openAnalysis} />
            )}
            {page === 'Prepare' && (
              <PreparePage
                key={prepareEntry}
                go={go}
                entry={prepareEntry}
                roles={roles}
                workspace={workspace}
                roleId={roleId}
                onRoleChange={changeRole}
                reload={async () => {
                  await reloadWorkspace()
                  bump()
                }}
                openAnalysis={openAnalysis}
              />
            )}
            {page === 'Analysis' && !analysisId && <section className="stack">
              <header className="page-head"><h1>Résumé analysis</h1></header>
              <Empty title="Create your first comparison" action={<button onClick={() => go('Prepare')}>
                {workspace.profile.raw ? 'Choose a target' : 'Add your résumé'}</button>}>
                Compare your résumé with a job description to see required skills, supporting project evidence and gaps.
              </Empty>
            </section>}
            {page === 'Analysis' && analysisId && (
              <AnalysisPage key={analysisId} id={analysisId} role={role} roles={roles} go={go} reloadWorkspace={reloadWorkspace} />
            )}
            {page === 'Roadmap' && (
              <RoadmapPage analysisId={analysisId} roles={roles} roleId={roleId} go={go} practice={topic=>{go('Practice');setPracticeTopic(topic)}} />
            )}
            {page === 'Practice' && <PracticePage topic={practiceTopic} roleId={roleId} onFinished={bump} go={go} />}
            {page === 'Interview' && (
              <InterviewPage go={go} role={role} roles={roles} onRoleChange={changeRole} onChanged={bump} />
            )}
            {page === 'Jobs' && <JobsPage roles={roles} roleId={roleId} go={go} onTracked={bump} openAnalysis={openAnalysis} />}
            {page === 'Tracker' && <TrackerPage prepare={id => openAnalysis(id, 'Roadmap')} go={go} onChanged={bump} />}
          </div>
        </main>
      </div>
    </div>
  )
}

createRoot(document.getElementById('root')!).render(<App />)
