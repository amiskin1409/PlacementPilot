# PlacementPilot Design System (Phase 14)

**Direction:** Direction A — Indigo & Teal Career Analytics (Light + Dark + System)

## 1. Colour tokens (`src/style.css`)

| Token | Light | Dark | Role |
| --- | --- | --- | --- |
| `--paper` | `#f8fafc` | `#0b1120` | Application canvas |
| `--card` | `#ffffff` | `#111827` | Elevated panel & card surface |
| `--surface-2` | `#f1f5f9` | `#1e293b` | Secondary containers, inputs, table headers |
| `--line` | `#e2e8f0` | `#232f42` | Hairline borders & dividers |
| `--ink` | `#0f172a` | `#f1f5f9` | Primary text |
| `--ink-soft` | `#475569` | `#94a3b8` | Secondary labels & metadata |
| `--primary` | `#3730a3` | `#818cf8` | Primary actions, active nav, focus accents |
| `--primary-2` | `#4f46e5` | `#6366f1` | Interactive fills & chart strokes |
| `--accent` | `#0d9488` | `#2dd4bf` | Progress indicators, positive highlights |
| `--good` | `#059669` | `#34d399` | Verified evidence & passing checks |
| `--amber` | `#b45309` | `#fbbf24` | Caution / awaiting verification |
| `--red` | `#dc2626` | `#f87171` | Errors & missing requirements |

## 2. Typography & numeric formatting

- **Font stack:** `"Segoe UI Variable Text", "Inter", "Segoe UI", system-ui, -apple-system, sans-serif` (zero external network font requests; fully offline-capable).
- **Tabular figures:** `.tabular-nums` applied to `CountUp`, `Ring`, `Bar`, `Sparkline`, and metric cards so percentages and counters never jitter.

## 3. Theme persistence & anti-flash

- Managed by `src/theme.ts` (`useTheme`, `applyTheme`, `resolveTheme`) and persisted in `localStorage` under `pp_theme` (`light` | `dark` | `system`).
- `index.html` executes an inline synchronous script in `<head>` before React mounts to set `document.documentElement.dataset.theme` and `style.colorScheme`.

## 4. Iconography & motion

- **Icon library:** `lucide-react` (`14px`–`17px` stroke icons with `aria-hidden="true"` when paired with text, or explicit `aria-label` on icon-only controls).
- **Motion:** GPU-composited CSS transitions (`pageFade`, `shimmer` skeletons, progress bar fills, sidebar collapse) and `requestAnimationFrame` `CountUp`; all animations collapse under `@media (prefers-reduced-motion: reduce)`.
