import type { ReactNode } from 'react'
import type { Fields } from './api'
import { scoreTone } from './api'

export function Ring({ score, size = 108, caption }: { score: number; size?: number; caption?: string }) {
  const radius = size / 2 - 8
  const circumference = 2 * Math.PI * radius
  const offset = circumference - (Math.min(100, Math.max(0, score)) / 100) * circumference
  return (
    <div className={`ring ${scoreTone(score)}`} style={{ width: size, height: size }}>
      <svg viewBox={`0 0 ${size} ${size}`} aria-hidden="true">
        <circle className="ring-track" cx={size / 2} cy={size / 2} r={radius} />
        <circle
          className="ring-value"
          cx={size / 2}
          cy={size / 2}
          r={radius}
          strokeDasharray={circumference}
          strokeDashoffset={offset}
        />
      </svg>
      <div className="ring-label">
        <strong>{Math.round(score)}</strong>
        {caption && <small>{caption}</small>}
      </div>
    </div>
  )
}

export function Bar({ value, label }: { value: number; label?: string }) {
  return (
    <div className="bar">
      {label && <div className="bar-head"><span>{label}</span><b>{Math.round(value)}%</b></div>}
      <div className="bar-track"><div className={`bar-fill ${scoreTone(value)}`} style={{ width: `${Math.min(100, Math.max(0, value))}%` }} /></div>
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
}: {
  title?: string
  eyebrow?: string
  actions?: ReactNode
  children: ReactNode
  className?: string
}) {
  return (
    <section className={`panel ${className}`}>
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
  return <div className="loading"><span className="spinner" />{label}</div>
}

export function ErrorNote({ error }: { error: string }) {
  return error ? <p className="error" role="alert">{error}</p> : null
}

export function FieldEditor({ fields, onChange }: { fields: Fields; onChange: (fields: Fields) => void }) {
  return (
    <div className="fields">
      {Object.entries(fields).map(([key, lines]) => (
        <label key={key}>
          <span>{key}</span>
          <textarea
            rows={key === 'summary' ? 3 : 4}
            value={lines.join('\n')}
            onChange={(event) => onChange({ ...fields, [key]: event.target.value.split('\n') })}
          />
          <small>One item per line.</small>
        </label>
      ))}
    </div>
  )
}

export function StrengthTag({ strength }: { strength: string }) {
  const tone = strength === 'strong' || strength === 'demonstrated' ? 'good' : strength === 'claimed' ? 'mid' : strength === 'related' ? 'info' : 'low'
  return <Tag tone={tone}>{strength}</Tag>
}
