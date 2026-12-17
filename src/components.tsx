import { useEffect, useId, useState, type CSSProperties, type ReactNode, type TouchEventHandler } from 'react'
import { AlertCircle, Check, Circle, TrendingDown, TrendingUp } from 'lucide-react'
import type { Fields } from './api'
import { scoreTone } from './api'

function reducedMotion() {
  return typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches
}

export function CountUp({ value, decimals = 0, duration = 700 }: { value: number; decimals?: number; duration?: number }) {
  const [shown, setShown] = useState(reducedMotion() ? value : 0)

  useEffect(() => {
    if (reducedMotion()) {
      setShown(value)
      return
    }
    let frame = 0
    const start = performance.now()
    const tick = (now: number) => {
      const progress = Math.min(1, (now - start) / duration)
      const eased = 1 - Math.pow(1 - progress, 3)
      setShown(value * eased)
      if (progress < 1) frame = requestAnimationFrame(tick)
    }
    frame = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(frame)
  }, [value, duration])

  return <span className="tabular-nums">{shown.toFixed(decimals)}</span>
}

export function Ring({ score, size = 108, caption }: { score: number; size?: number; caption?: string }) {
  const radius = size / 2 - 8
  const circumference = 2 * Math.PI * radius
  const offset = circumference - (Math.min(100, Math.max(0, score)) / 100) * circumference
  const style = {
    '--ring-size': size + 'px',
    '--circumference': circumference,
    '--offset': offset,
  } as CSSProperties
  return (
    <div className={`ring ${scoreTone(score)}`} style={style} role="img" aria-label={`${score} out of 100${caption ? ` ${caption}` : ''}`}>
      <svg viewBox={`0 0 ${size} ${size}`} aria-hidden="true">
        <circle className="ring-track" cx={size / 2} cy={size / 2} r={radius} />
        <circle
          className="ring-value"
          cx={size / 2}
          cy={size / 2}
          r={radius}
          strokeDasharray={circumference}
        />
      </svg>
      <div className="ring-label">
        <strong className="tabular-nums">{score}%</strong>
        {caption && <small>{caption}</small>}
      </div>
    </div>
  )
}

export function Bar({ value, label }: { value: number; label?: string }) {
  const safe = Math.min(100, Math.max(0, value))
  return (
    <div className="bar" role="progressbar" aria-valuenow={Math.round(safe)} aria-valuemin={0} aria-valuemax={100} aria-label={label}>
      {label && <div className="bar-head"><span>{label}</span><b className="tabular-nums">{Math.round(value)}%</b></div>}
      <div className="bar-track"><div className={`bar-fill ${scoreTone(value)}`} style={{ width: `${safe}%` }} /></div>
    </div>
  )
}

export function Sparkline({ values, label }: { values: number[]; label?: string }) {
  const width = 320
  const height = 76
  const raw = useId()
  const id = raw.replace(/[^a-zA-Z0-9]/g, '')
  const series = values.length ? values : [0]
  const x = (index: number) => (series.length === 1 ? width / 2 : (index / (series.length - 1)) * width)
  const y = (value: number) => height - 7 - (Math.max(0, Math.min(100, value)) / 100) * (height - 18)
  const line = series.map((value, index) => `${index ? 'L' : 'M'}${x(index).toFixed(1)},${y(value).toFixed(1)}`).join(' ')
  const area = `${line} L${width},${height} L0,${height} Z`
  const latest = series[series.length - 1]
  const previous = series.length > 1 ? series[series.length - 2] : latest
  const delta = Math.round(latest - previous)

  return (
    <div className="sparkline">
      {label && (
        <div className="sparkline-head">
          <span>{label}</span>
          <b className="tabular-nums">{Math.round(latest)}%</b>
          {series.length > 1 && (
            <em className={delta >= 0 ? 'up' : 'down'}>
              {delta >= 0 ? <TrendingUp size={13} aria-hidden="true" /> : <TrendingDown size={13} aria-hidden="true" />}
              {' '}{Math.abs(delta)}
            </em>
          )}
        </div>
      )}
      <svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label={`Score trend: ${series.map((value) => Math.round(value)).join(', ')} percent`}>
        <defs>
          <linearGradient id={`spark-${id}`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="var(--accent)" stopOpacity=".28" />
            <stop offset="100%" stopColor="var(--accent)" stopOpacity="0" />
          </linearGradient>
        </defs>
        <path d={area} fill={`url(#spark-${id})`} />
        <path d={line} className="spark-line" pathLength={1} fill="none" stroke="var(--accent)" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
        {series.map((value, index) => (
          <circle key={index} cx={x(index)} cy={y(value)} r={index === series.length - 1 ? 4.2 : 2.5} fill={index === series.length - 1 ? 'var(--accent)' : 'var(--card)'} stroke="var(--accent)" strokeWidth="2" />
        ))}
      </svg>
    </div>
  )
}

export function Radar({ parts, score, size = 292 }: { parts: { label: string; score: number }[]; score: number; size?: number }) {
  const cx = size / 2
  const cy = size / 2
  const radius = size * 0.255
  const labelRadius = size * 0.385
  const count = Math.max(3, parts.length)
  const angle = (index: number) => -Math.PI / 2 + (2 * Math.PI * index) / count
  const point = (index: number, distance: number) => {
    const theta = angle(index)
    return [cx + Math.cos(theta) * distance, cy + Math.sin(theta) * distance] as const
  }
  const polygon = (distance: number) => Array.from({ length: count }, (_, index) => point(index, distance).join(',')).join(' ')
  const data = parts.map((part, index) => point(index, radius * Math.max(0.04, Math.min(1, part.score / 100))))

  return (
    <svg className="radar" viewBox={`-42 -6 ${size + 84} ${size + 12}`} role="img" aria-label={`Readiness ${score} out of 100. ${parts.map((part) => `${part.label} ${Math.round(part.score)}`).join(', ')}.`}>
      {[0.25, 0.5, 0.75, 1].map((scale) => (
        <polygon key={scale} points={polygon(radius * scale)} fill="none" stroke="var(--line)" strokeWidth={scale === 1 ? 1.3 : 1} />
      ))}
      {Array.from({ length: count }, (_, index) => {
        const [x, y] = point(index, radius)
        return <line key={index} x1={cx} y1={cy} x2={x} y2={y} stroke="var(--line)" strokeWidth="1" />
      })}
      <polygon points={data.map((value) => value.join(',')).join(' ')} className="radar-data" />
      {data.map(([x, y], index) => <circle key={index} cx={x} cy={y} r="3.4" className="radar-dot" />)}
      {parts.map((part, index) => {
        const [lx, ly] = point(index, labelRadius)
        const cos = Math.cos(angle(index))
        const anchor = Math.abs(cos) < 0.2 ? 'middle' : cos > 0 ? 'start' : 'end'
        return (
          <text key={part.label} x={lx} y={ly + 3} textAnchor={anchor} className="radar-axis-label">
            {part.label}
          </text>
        )
      })}
      <text x={cx} y={cy - 2} textAnchor="middle" className="radar-score"><CountUp value={score} /></text>
      <text x={cx} y={cy + 16} textAnchor="middle" className="radar-caption">readiness</text>
    </svg>
  )
}

export function Confetti({ pieces = 24 }: { pieces?: number }) {
  const colors = ['var(--primary)', 'var(--accent)', '#f59e0b', '#e2e8f0']
  return (
    <div className="confetti" aria-hidden="true">
      {Array.from({ length: pieces }, (_, index) => (
        <span
          key={index}
          style={{
            left: `${(index * 37) % 100}%`,
            animationDelay: `${(index % 8) * 0.1}s`,
            background: colors[index % colors.length],
            width: index % 3 === 0 ? 5 : 8,
            height: index % 4 === 0 ? 10 : 6,
            transform: `rotate(${index * 23}deg)`,
          }}
        />
      ))}
    </div>
  )
}

export function Tag({ children, tone = '' }: { children: ReactNode; tone?: string }) {
  return <span className={`tag ${tone}`}>{children}</span>
}

export function Panel({
  title,
  eyebrow,
  actions,
  children,
  className = '',
  onTouchStart,
  onTouchEnd,
}: {
  title?: string
  eyebrow?: string
  actions?: ReactNode
  children: ReactNode
  className?: string
  onTouchStart?: TouchEventHandler<HTMLElement>
  onTouchEnd?: TouchEventHandler<HTMLElement>
}) {
  return (
    <section className={`panel ${className}`} onTouchStart={onTouchStart} onTouchEnd={onTouchEnd}>
      {(title || eyebrow || actions) && (
        <header className="panel-head">
          <div>
            {eyebrow && <p className="eyebrow">{eyebrow}</p>}
            {title && <h2>{title}</h2>}
          </div>
          {actions && <div className="panel-actions">{actions}</div>}
        </header>
      )}
      {children}
    </section>
  )
}

export function Empty({ title, children, action }: { title: string; children?: ReactNode; action?: ReactNode }) {
  return (
    <div className="empty">
      <h3>{title}</h3>
      {children && <p>{children}</p>}
      {action}
    </div>
  )
}

export function Loading({ label = 'Loading…' }: { label?: string }) {
  return (
    <div className="loading" role="status" aria-live="polite" aria-busy="true">
      <span className="spinner" aria-hidden="true" />
      <span>{label}</span>
    </div>
  )
}

export function SkeletonBlock({ label = 'Loading workspace…' }: { label?: string }) {
  return (
    <div className="stack" role="status" aria-live="polite" aria-busy="true">
      <span className="sr-only">{label}</span>
      <div className="skeleton skeleton-hero" aria-hidden="true" />
      <div className="grid-3" aria-hidden="true">
        <div className="skeleton skeleton-card" />
        <div className="skeleton skeleton-card" />
        <div className="skeleton skeleton-card" />
      </div>
    </div>
  )
}

export function StatusMessage({ busy, note }: { busy?: boolean; note?: string }) {
  if (!busy && !note) return null
  return (
    <p className={busy ? 'status working' : 'status'} role="status" aria-live="polite">
      {busy && <span className="spinner" aria-hidden="true" />}
      {busy ? 'Working…' : note}
    </p>
  )
}

export function ErrorNote({ error }: { error: string }) {
  return error ? (
    <p className="error" role="alert">
      <AlertCircle size={16} aria-hidden="true" />
      <span>{error}</span>
    </p>
  ) : null
}

const OPTIONAL_EMPTY_KEYS = new Set(['certifications', 'achievements', 'coursework', 'eligibility', 'deadlines', 'review'])

export function FieldEditor({ fields, onChange }: { fields: Fields; onChange: (fields: Fields) => void }) {
  const entries = Object.entries(fields)
  const primary = entries.filter(([key, lines]) => !OPTIONAL_EMPTY_KEYS.has(key) || lines.some((line) => line.trim()))
  const emptyOptional = entries.filter(([key, lines]) => OPTIONAL_EMPTY_KEYS.has(key) && lines.every((line) => !line.trim()))

  const renderField = ([key, lines]: [string, string[]]) => {
    const rows = Math.min(10, Math.max(key === 'summary' ? 2 : 3, lines.length + 1))
    return (
      <label key={key}>
        <span>{key}</span>
        <textarea
          aria-label={key}
          placeholder={key === 'experience' ? 'No professional experience listed.' : undefined}
          rows={rows}
          value={lines.join('\n')}
          onChange={(event) => onChange({ ...fields, [key]: event.target.value.split('\n') })}
        />
        <small>One item per line.</small>
      </label>
    )
  }

  return (
    <div className="stack-sm">
      <div className="fields">{primary.map(renderField)}</div>
      {emptyOptional.length > 0 && (
        <details className="empty-fields-disclosure">
          <summary>Empty optional sections ({emptyOptional.length})</summary>
          <div className="fields">{emptyOptional.map(renderField)}</div>
        </details>
      )}
    </div>
  )
}

const mandatoryLabels = {
  demonstrated: 'Demonstrated', associated: 'Project or experience association',
  academic_or_listed: 'Academic or listed', verify: 'Requires verification · indirect evidence',
  missing: 'Missing',
} as const

export function MandatoryBreakdown({ groups }: { groups: import('./api').MandatoryStates }) {
  return (
    <section className="mandatory-breakdown">
      <h3 className="subhead">Mandatory requirements</h3>
      <p className="mandatory-awaiting">
        Awaiting verification: {groups.associated.length + groups.academic_or_listed.length + groups.verify.length}
      </p>
      <ul className="mandatory-list">
        {(Object.keys(mandatoryLabels) as (keyof typeof mandatoryLabels)[]).map((key) => (
          <li key={key} className={`mandatory-row tone-${key}`}>
            <strong>{mandatoryLabels[key]} ({groups[key].length})</strong> · {groups[key].join(', ') || 'None'}
          </li>
        ))}
      </ul>
    </section>
  )
}

export function StrengthTag({ strength }: { strength: string }) {
  const tone = strength === 'strong' || strength === 'demonstrated' ? 'good' : strength === 'claimed' ? 'mid' : strength === 'related' ? 'info' : 'low'
  return <Tag tone={tone}>{strength}</Tag>
}

export function JourneySteps({ step }: { step: number }) {
  return (
    <ol className="wizard-steps" aria-label="Résumé to export">
      {['Source', 'Résumé', 'Target', 'Requirements', 'Match', 'Export'].map((label, index) => (
        <li
          key={label}
          aria-current={step === index + 1 ? 'step' : undefined}
          className={step === index + 1 ? 'current' : step > index + 1 ? 'done' : ''}
        >
          <span>{step > index + 1 ? <Check size={12} aria-hidden="true" /> : index + 1}</span>
          {label}
        </li>
      ))}
    </ol>
  )
}

export { Circle }
