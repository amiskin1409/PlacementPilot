import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { createRoot } from 'react-dom/client'
import type { Role, Workspace } from './api'
import { api } from './api'
import './style.css'
import AnalysisPage from './pages/Analysis'
import DashboardPage from './pages/Dashboard'
import InterviewPage from './pages/Interview'
import JobsPage from './pages/Jobs'
import PracticePage from './pages/Practice'
import ProfilePage from './pages/Profile'
import RoadmapPage from './pages/Roadmap'
import TargetsPage from './pages/Targets'
import TrackerPage from './pages/Tracker'

type Page = 'Dashboard' | 'Profile' | 'Targets' | 'Analysis' | 'Roadmap' | 'Practice' | 'Interview' | 'Jobs' | 'Tracker'

const PAGES: Page[] = ['Dashboard', 'Profile', 'Targets', 'Analysis', 'Roadmap', 'Practice', 'Interview', 'Jobs', 'Tracker']

const NAV: { group: string; items: { page: Page; label: string; icon: string }[] }[] = [
  { group: 'Overview', items: [{ page: 'Dashboard', label: 'Dashboard', icon: '◈' }] },
  {
    group: 'Prepare',
    items: [
      { page: 'Profile', label: 'Master résumé', icon: '▤' },
      { page: 'Targets', label: 'Targets', icon: '◎' },
      { page: 'Analysis', label: 'Analysis', icon: '◍' },
      { page: 'Roadmap', label: 'Roadmap', icon: '⌁' },
    ],
  },
  {
    group: 'Practise',
    items: [
      { page: 'Practice', label: 'Mock tests', icon: '⏱' },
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
  const [register, setRegister] = useState(false)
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
        <div>
          <p className="eyebrow">PLACEMENT READINESS</p>
          <h1>Stop sending<br />the same résumé.</h1>
          <p>Analyse the role, prove the gaps, practise under a timer and walk into the interview with a plan.</p>
          <ul className="auth-points">
            <li>Explainable résumé–role matching</li>
            <li>Roadmap with free resources and mini projects</li>
            <li>Timed aptitude, technical and debugging tests</li>
            <li>Matched jobs and a live mock-interview partner</li>
          </ul>
        </div>
        <small>Local demo · your résumé stays on this machine.</small>
      </section>
      <form className="auth-form" onSubmit={submit}>
        <p className="eyebrow">STUDENT WORKSPACE</p>
        <h2>{register ? 'Create your account' : 'Welcome back'}</h2>
        <label><span>Email</span><input type="email" autoComplete="email" required value={email} onChange={(event) => setEmail(event.target.value)} /></label>
        <label><span>Password</span><input type="password" minLength={10} maxLength={128} required autoComplete={register ? 'new-password' : 'current-password'} value={password} onChange={(event) => setPassword(event.target.value)} /></label>
        {register && <small>Use at least 10 characters.</small>}
        {error && <p className="error" role="alert">{error}</p>}
        <button disabled={busy}>{busy ? 'Please wait…' : register ? 'Create account' : 'Sign in'}</button>
        <button type="button" className="quiet" onClick={() => { setRegister(!register); setError('') }}>
          {register ? 'Use an existing account' : 'Create an account'}
        </button>
        <p className="fine-print">Demo accounts: asha@demo.local / dev@demo.local · DemoPlacement123!</p>
      </form>
    </div>
  )
}

function App() {
  const [workspace, setWorkspace] = useState<Workspace | null>(null)
  const [roles, setRoles] = useState<Role[]>([])
  const [roleId, setRoleId] = useState(() => localStorage.getItem('pp_role') ?? 'software-engineer')
  const [page, setPage] = useState<Page>('Dashboard')
  const [analysisId, setAnalysisId] = useState<string | null>(() => localStorage.getItem('pp_analysis'))
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [refresh, setRefresh] = useState(0)
  const [menu, setMenu] = useState(false)

  const bump = useCallback(() => setRefresh((value) => value + 1), [])

  const loadRoles = useCallback(async () => {
    const list = await api<Role[]>('roles')
    setRoles(list)
    if (!list.some((role) => role.id === roleId) && list[0]) setRoleId(list[0].id)
  }, [roleId])

  function init(next: Workspace) {
    setWorkspace(next)
    setPage(next.profile.raw ? 'Dashboard' : 'Profile')
    if (analysisId && !next.items.some((item) => item.id === analysisId)) {
      setAnalysisId(null)
      localStorage.removeItem('pp_analysis')
    }
  }

  useEffect(() => {
    let live = true
    api<Workspace>('workspace')
      .then((value) => {
        if (!live) return
        init(value)
        void loadRoles()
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
    if (analysisId) localStorage.setItem('pp_analysis', analysisId)
    else localStorage.removeItem('pp_analysis')
  }, [analysisId])

  async function reloadWorkspace() {
    const next = await api<Workspace>('workspace')
    setWorkspace(next)
  }

  function go(next: string) {
    if (!PAGES.includes(next as Page)) return
    if ((next === 'Analysis' || next === 'Roadmap') && !analysisId) {
      setPage('Targets')
    } else {
      setPage(next as Page)
    }
    setMenu(false)
  }

  function openAnalysis(id: string) {
    setAnalysisId(id)
    setPage('Analysis')
    setMenu(false)
  }

  function changeRole(id: string) {
    setRoleId(id)
    bump()
  }

  async function signOut() {
    await api('logout', 'POST').catch(() => undefined)
    setWorkspace(null)
    setRoles([])
    setAnalysisId(null)
    setPage('Dashboard')
    localStorage.removeItem('pp_analysis')
    localStorage.removeItem('pp_attempt')
    localStorage.removeItem('pp_answers')
  }

  if (loading) return <main className="boot"><span className="spinner" />Opening PlacementPilot…</main>
  if (!workspace) return <Auth onReady={(value) => { init(value); void loadRoles(); setLoading(false) }} />

  const role = roles.find((item) => item.id === roleId)
  const hasAnalysis = Boolean(analysisId)

  return (
    <div className={`shell ${menu ? 'menu-open' : ''}`}>
      <aside className="sidebar">
        <Brand />
        <nav>
          {NAV.map((group) => (
            <div className="nav-group" key={group.group}>
              <p className="eyebrow">{group.group}</p>
              {group.items.map((item) => {
                const disabled = (item.page === 'Analysis' || item.page === 'Roadmap') && !hasAnalysis
                return (
                  <button
                    key={item.page}
                    className={page === item.page ? 'nav-item active' : 'nav-item'}
                    disabled={disabled}
                    title={disabled ? 'Create a target first' : item.label}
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
        </div>
      </aside>

      <div className="main">
        <header className="topbar">
          <button className="menu-button" aria-label="Toggle navigation" onClick={() => setMenu(!menu)}>☰</button>
          <div className="topbar-context">
            <small>{role?.name ?? 'Choose a role'}</small>
            <strong>{page}</strong>
          </div>
          <div className="topbar-actions">
            <button className="quiet" onClick={() => go('Practice')}>Quick test</button>
            <button onClick={() => go('Targets')}>New target</button>
          </div>
        </header>

        <main className="content">
          {error && <p className="error" role="alert">{error}</p>}

          {page === 'Dashboard' && (
            <DashboardPage roles={roles} refresh={refresh} go={go} openAnalysis={openAnalysis} />
          )}
          {page === 'Profile' && (
            <ProfilePage workspace={workspace} role={role} go={go} reload={async () => { await reloadWorkspace(); bump() }} />
          )}
          {page === 'Targets' && (
            <TargetsPage
              roles={roles}
              workspace={workspace}
              roleId={roleId}
              onRoleChange={changeRole}
              reload={reloadWorkspace}
              openAnalysis={openAnalysis}
            />
          )}
          {page === 'Analysis' && analysisId && (
            <AnalysisPage id={analysisId} role={role} go={go} reloadWorkspace={reloadWorkspace} />
          )}
          {page === 'Roadmap' && (
            <RoadmapPage analysisId={analysisId} roles={roles} roleId={roleId} go={go} />
          )}
          {page === 'Practice' && <PracticePage roleId={roleId} onFinished={bump} />}
          {page === 'Interview' && (
            <InterviewPage role={role} roles={roles} onRoleChange={changeRole} onChanged={bump} />
          )}
          {page === 'Jobs' && <JobsPage roles={roles} roleId={roleId} go={go} onTracked={bump} />}
          {page === 'Tracker' && <TrackerPage go={go} onChanged={bump} />}
        </main>
      </div>
    </div>
  )
}

createRoot(document.getElementById('root')!).render(<App />)
