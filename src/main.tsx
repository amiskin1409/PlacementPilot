import { useCallback, useEffect, useRef, useState, type FormEvent, type ReactNode, type TouchEvent } from 'react'
import { createRoot } from 'react-dom/client'
import {
  BarChart3,
  Briefcase,
  Compass,
  Eye,
  EyeOff,
  FileText,
  KanbanSquare,
  LayoutDashboard,
  LogOut,
  Map as MapIcon,
  Menu,
  Mic,
  Monitor,
  Moon,
  PanelLeftClose,
  PanelLeftOpen,
  Plus,
  Sun,
  Timer,
  Trash2,
  X,
  Zap,
} from 'lucide-react'
import type { Role, Workspace } from './api'
import { api, clearApiCache } from './api'
import { invalidateAIStatus } from './ai'
import { Empty } from './components'
import { useTheme, type ThemePreference } from './theme'
import { AIStatusBadge, useAIStatus } from './ai'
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

const NAV: { group: string; items: { page: Page; label: string; icon: ReactNode }[] }[] = [
  {
    group: 'Overview',
    items: [{ page: 'Dashboard', label: 'Dashboard', icon: <LayoutDashboard size={17} strokeWidth={1.8} /> }],
  },
  {
    group: 'Prepare',
    items: [
      { page: 'Prepare', label: 'Prepare', icon: <FileText size={17} strokeWidth={1.8} /> },
      { page: 'Analysis', label: 'Analysis', icon: <BarChart3 size={17} strokeWidth={1.8} /> },
      { page: 'Roadmap', label: 'Roadmap', icon: <MapIcon size={17} strokeWidth={1.8} /> },
    ],
  },
  {
    group: 'Practise',
    items: [
      { page: 'Practice', label: 'Practice library', icon: <Timer size={17} strokeWidth={1.8} /> },
      { page: 'Interview', label: 'Live interview', icon: <Mic size={17} strokeWidth={1.8} /> },
    ],
  },
  {
    group: 'Apply',
    items: [
      { page: 'Jobs', label: 'Matched jobs', icon: <Briefcase size={17} strokeWidth={1.8} /> },
      { page: 'Tracker', label: 'Tracker', icon: <KanbanSquare size={17} strokeWidth={1.8} /> },
    ],
  },
]

function Brand({ collapsed = false }: { collapsed?: boolean }) {
  return (
    <div className="brand">
      <span className="brand-mark" aria-hidden="true">
        <Compass size={17} strokeWidth={2.1} />
      </span>
      {!collapsed && <span className="brand-name">PlacementPilot</span>}
    </div>
  )
}

function ThemeSwitch({
  preference,
  onChange,
  compact = false,
}: {
  preference: ThemePreference
  onChange: (next: ThemePreference) => void
  compact?: boolean
}) {
  const options: { value: ThemePreference; label: string; icon: ReactNode }[] = [
    { value: 'light', label: 'Light theme', icon: <Sun size={14} strokeWidth={1.9} /> },
    { value: 'dark', label: 'Dark theme', icon: <Moon size={14} strokeWidth={1.9} /> },
    { value: 'system', label: 'System theme', icon: <Monitor size={14} strokeWidth={1.9} /> },
  ]
  return (
    <div className={`theme-switch ${compact ? 'compact' : ''}`} role="group" aria-label="Color theme">
      {options.map((opt) => (
        <button
          key={opt.value}
          type="button"
          className={`theme-btn ${preference === opt.value ? 'active' : ''}`}
          aria-label={opt.label}
          aria-pressed={preference === opt.value}
          title={opt.label}
          onClick={() => onChange(opt.value)}
        >
          {opt.icon}
          {!compact && <span>{opt.value.charAt(0).toUpperCase() + opt.value.slice(1)}</span>}
        </button>
      ))}
    </div>
  )
}

function Auth({
  onReady,
  themePreference,
  onThemeChange,
}: {
  onReady: (workspace: Workspace) => void
  themePreference: ThemePreference
  onThemeChange: (next: ThemePreference) => void
}) {
  const [register, setRegister] = useState(() => {
    const mode = new URLSearchParams(window.location.search).get('mode')
    if (mode === 'register' || mode === 'login') return mode === 'register'
    return !localStorage.getItem('pp_returning')
  })
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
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
        <div className="auth-top">
          <Brand />
          <ThemeSwitch preference={themePreference} onChange={onThemeChange} compact />
        </div>
        <div className="auth-copy">
          <p className="eyebrow">PLACEMENT READINESS PLATFORM</p>
          <h1>Your placement<br />workspace.</h1>
          <p>
            Start with one master résumé, compare against real role requirements, track skill evidence,
            and prepare with timed mock tests.
          </p>
          <ul className="auth-points">
            <li>Evidence-backed ATS &amp; skill-gap breakdown</li>
            <li>Adaptive study roadmaps &amp; server-timed practice</li>
            <li>Immutable tailored PDF exports &amp; application tracker</li>
          </ul>
        </div>
        <img className="auth-art" src="/illustrations/auth-hero.svg" alt="" aria-hidden="true" />
      </section>
      <form className="auth-form" onSubmit={submit}>
        <p className="eyebrow">STUDENT WORKSPACE</p>
        <h2>{register ? 'Create your account' : 'Welcome back'}</h2>
        <p className="muted auth-sub">
          {register
            ? 'This server stores your résumé, targets and progress. Use sample data when exploring a hosted demo.'
            : 'Sign in to continue your preparation. Your workspace is stored on this server.'}
        </p>
        <label>
          <span>Email</span>
          <input
            type="email"
            autoComplete="email"
            placeholder="student@college.edu"
            required
            value={email}
            onChange={(event) => setEmail(event.target.value)}
          />
        </label>
        <label>
          <span>Password</span>
          <div className="password-field">
            <input
              type={showPassword ? 'text' : 'password'}
              minLength={10}
              maxLength={128}
              required
              autoComplete={register ? 'new-password' : 'current-password'}
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
            <button
              type="button"
              className="password-toggle"
              aria-label={showPassword ? 'Hide password' : 'Show password'}
              aria-pressed={showPassword}
              onClick={() => setShowPassword((value) => !value)}
            >
              {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
            </button>
          </div>
        </label>
        {register && <small className="field-hint">Use at least 10 characters.</small>}
        {error && <p className="error" role="alert">{error}</p>}
        <button disabled={busy}>{busy ? 'Please wait…' : register ? 'Create account' : 'Sign in'}</button>
        <button
          type="button"
          disabled={busy}
          className="quiet"
          onClick={() => {
            setRegister(!register)
            setError('')
          }}
        >
          {register ? 'Use an existing account' : 'Create an account'}
        </button>
      </form>
    </div>
  )
}

function App() {
  const { preference: themePref, setPreference: setThemePref } = useTheme()
  const { status: aiStatus } = useAIStatus()
  const [workspace, setWorkspace] = useState<Workspace | null>(null)
  const [roles, setRoles] = useState<Role[]>([])
  const [practiceTopic, setPracticeTopic] = useState('')
  const [roleId, setRoleId] = useState(() => localStorage.getItem('pp_role') ?? 'software-engineer')
  const [prepareEntry, setPrepareEntry] = useState<'resume' | 'target'>('target')
  const [page, setPage] = useState<Page>('Dashboard')
  const [analysisId, setAnalysisId] = useState<string | null>(() => localStorage.getItem('pp_analysis'))
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [refresh, setRefresh] = useState(0)
  const [menu, setMenu] = useState(false)
  const [sidebarCollapsed, setSidebarCollapsed] = useState(() => {
    try {
      return localStorage.getItem('pp_sidebar_collapsed') === '1'
    } catch {
      return false
    }
  })
  const edge = useRef<{ x: number; y: number } | null>(null)
  const content = useRef<HTMLElement>(null)
  const lastPage = useRef<Page | null>(null)

  const bump = useCallback(() => {
    clearApiCache()
    setRefresh((value) => value + 1)
  }, [])

  const loadRoles = useCallback(async () => {
    const list = await api<Role[]>('roles')
    setRoles(list)
    if (!list.some((role) => role.id === roleId) && list[0]) setRoleId(list[0].id)
  }, [roleId])

  function init(next: Workspace) {
    setWorkspace(next)
    setPage(next.profile.raw ? 'Dashboard' : 'Prepare')
    setAnalysisId(next.items.find((item) => item.id === analysisId)?.id ?? next.items[0]?.id ?? null)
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
    try {
      localStorage.setItem('pp_sidebar_collapsed', sidebarCollapsed ? '1' : '0')
    } catch {
      // ignore storage errors
    }
  }, [sidebarCollapsed])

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
      await api('account', 'DELETE', { password: deletionPassword })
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
    clearApiCache()
    invalidateAIStatus()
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

  if (loading) {
    return (
      <main className="boot" role="status" aria-live="polite" aria-busy="true">
        <span className="spinner" aria-hidden="true" />
        Opening PlacementPilot…
      </main>
    )
  }

  if (!workspace) {
    return (
      <Auth
        themePreference={themePref}
        onThemeChange={setThemePref}
        onReady={(value) => {
          init(value)
          void loadRoles().catch((err: Error) => setError(err.message))
          setLoading(false)
        }}
      />
    )
  }

  const role = roles.find((item) => item.id === roleId)

  return (
    <div className={`shell ${menu ? 'menu-open' : ''} ${sidebarCollapsed ? 'sidebar-collapsed' : ''}`}>
      <a className="skip-link" href="#main-content">Skip to content</a>
      <aside className="sidebar">
        <div className="sidebar-head">
          <Brand collapsed={sidebarCollapsed} />
          <button
            type="button"
            className="sidebar-collapse"
            aria-label={sidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            aria-pressed={sidebarCollapsed}
            title={sidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            onClick={() => setSidebarCollapsed((value) => !value)}
          >
            {sidebarCollapsed ? <PanelLeftOpen size={16} /> : <PanelLeftClose size={16} />}
          </button>
        </div>

        <nav aria-label="Primary" id="primary-nav">
          {NAV.map((group) => (
            <div className="nav-group" key={group.group}>
              <p className="eyebrow">{group.group}</p>
              {group.items.map((item) => (
                <button
                  key={item.page}
                  className={page === item.page ? 'nav-item active' : 'nav-item'}
                  title={item.label}
                  aria-label={item.label}
                  aria-current={page === item.page ? 'page' : undefined}
                  onClick={() => go(item.page)}
                >
                  <span className="nav-icon" aria-hidden="true">{item.icon}</span>
                  <span className="nav-label">{item.label}</span>
                </button>
              ))}
            </div>
          ))}
        </nav>

        <div className="sidebar-foot">
          {!sidebarCollapsed && (
            <>
              <AIStatusBadge status={aiStatus} compact />
              <label className="role-picker">
                <span>Default role</span>
                <select value={roleId} onChange={(event) => changeRole(event.target.value)}>
                  {roles.map((item) => (
                    <option key={item.id} value={item.id}>{item.name}</option>
                  ))}
                </select>
              </label>
              <small className="account-email" title={workspace.email}>{workspace.email}</small>
            </>
          )}
          <button
            className="quiet signout-btn"
            aria-label="Sign out"
            title="Sign out"
            onClick={() => void signOut()}
          >
            <LogOut size={15} aria-hidden="true" />
            {!sidebarCollapsed && <span>Sign out</span>}
          </button>
          {!sidebarCollapsed && (
            <details className="delete-account">
              <summary>
                <Trash2 size={13} aria-hidden="true" /> Delete account
              </summary>
              <p>Permanently delete your résumé, analyses and preparation history.</p>
              <label>
                Current password
                <input
                  type="password"
                  autoComplete="current-password"
                  value={deletionPassword}
                  onChange={(event) => setDeletionPassword(event.target.value)}
                />
              </label>
              <button disabled={!deletionPassword} onClick={() => void deleteAccount()}>
                Permanently delete my account
              </button>
              {deletionError && <p role="alert">{deletionError}</p>}
            </details>
          )}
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
          >
            {menu ? <X size={18} /> : <Menu size={18} />}
          </button>
          <div className="topbar-context">
            <small>{role?.name ?? 'Choose a role'}</small>
            <strong>{page}</strong>
          </div>
          <div className="topbar-actions">
            <ThemeSwitch preference={themePref} onChange={setThemePref} compact />
            <button aria-label="Quick test" className="quiet" onClick={() => go('Practice')}>
              <Zap size={15} aria-hidden="true" /> <span>Quick test</span>
            </button>
            <button aria-label="New target" onClick={() => go('Prepare')}>
              <Plus size={15} aria-hidden="true" /> <span>New target</span>
            </button>
          </div>
        </header>

        <main className="content" id="main-content" ref={content} tabIndex={-1}>
          {error && <p className="error" role="alert">{error}</p>}

          <div className="page-enter" key={`${page}:${analysisId ?? ''}`}>
            {page === 'Dashboard' && (
              <DashboardPage refresh={refresh} target={workspace.items.find(item => item.id === analysisId)} go={go} openAnalysis={openAnalysis} />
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
            {page === 'Analysis' && !analysisId && (
              <section className="stack">
                <header className="page-head"><h1>Résumé analysis</h1></header>
                <Empty
                  title="Create your first comparison"
                  action={
                    <button onClick={() => go('Prepare')}>
                      {workspace.profile.raw ? 'Choose a target' : 'Add your résumé'}
                    </button>
                  }
                >
                  Compare your résumé with a job description to see required skills, supporting project evidence and gaps.
                </Empty>
              </section>
            )}
            {page === 'Analysis' && analysisId && (
              <AnalysisPage key={analysisId} id={analysisId} role={role} roles={roles} go={go} reloadWorkspace={reloadWorkspace} />
            )}
            {page === 'Roadmap' && (
              <RoadmapPage
                analysisId={analysisId}
                roles={roles}
                roleId={roleId}
                go={go}
                practice={(topic) => {
                  go('Practice')
                  setPracticeTopic(topic)
                }}
              />
            )}
            {page === 'Practice' && <PracticePage topic={practiceTopic} roleId={roleId} onFinished={bump} go={go} />}
            {page === 'Interview' && (
              <InterviewPage go={go} role={role} roles={roles} onRoleChange={changeRole} onChanged={bump} analysisId={analysisId} />
            )}
            {page === 'Jobs' && <JobsPage roles={roles} roleId={roleId} go={go} onTracked={bump} openAnalysis={openAnalysis} />}
            {page === 'Tracker' && <TrackerPage prepare={(id) => openAnalysis(id, 'Roadmap')} go={go} onChanged={bump} />}
          </div>
        </main>
      </div>
    </div>
  )
}

createRoot(document.getElementById('root')!).render(<App />)
