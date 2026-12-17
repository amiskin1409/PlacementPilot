# Phase 14C CSS verification

16 December 2026 · Compiled React client · Playwright with Chrome 159 on Windows

## Contrast

The Phase 14B dark rule wrapped the entire selector in `:where()`. Both the base button selector and the base link-button selector won the cascade. Chrome rendered white text on the dark theme’s `#818cf8` fill for both the interview drill button and the partner link.

Primary actions now use a theme-specific foreground with the existing indigo fill. Dark mode uses `#0b1120` on `#818cf8`. The base link color also comes from a theme token so quiet links can use their own surface and text colors. Light success, information and error text use darker shades from their existing color families. Chart fills and strokes still use the original palette.

| Mounted control or label | Light before | Light after | Dark before | Dark after |
| --- | ---: | ---: | ---: | ---: |
| Primary drill button and partner link | 9.93:1 | 9.93:1 | 2.98:1 | 6.31:1 |
| Quiet drill reset button | 17.85:1 | 17.85:1 | 13.35:1 | 13.35:1 |
| Success badge, running drill | 3.32:1 | 4.84:1 | 7.15:1 | 7.15:1 |
| Information badge, interview topic | 3.57:1 | 5.17:1 | 6.15:1 | 6.15:1 |
| Low-status badge, interview gap | 3.95:1 | 5.30:1 | 5.50:1 | 5.50:1 |

The attempt-history caution badge measured **4.51:1 in light mode** and **6.59:1 in dark mode** on the final build. The browser checks enforce 4.5:1 on the sampled normal-size text, using computed foregrounds and backgrounds and compositing translucent fills over their mounted ancestors.

## Mounted selectors and interactions

| Selector | Finding and verification |
| --- | --- |
| `.option.selected`, `.option.chosen` | Timed practice emits `.selected` for the checked radio. Answer review emits `.chosen` for an incorrect submitted choice and `.correct` for the answer key. Restored the live selection highlight and gave the review choices distinct error and success treatments. Changed and saved an answer, navigated away and back, submitted it and opened review in the browser. |
| `.check-pill.on`, `.check-pill.off` | Manual section selection mounts both states. Restored the selected fill and border and a dashed border for an unavailable section. A zero-question section could also appear checked because its name was in the default selection. Available counts now govern the displayed selection, estimate and start request. Exercised checked, unchecked and disabled native controls. |
| `.nav-dot.answered`, `.nav-dot.current` | The navigator previously rendered the same primary button for every question. Answered questions now have a success fill and an underlined number. The current question has its own inset border, including when answered. The buttons expose the question number, answer status and current step to assistive technology. |
| `.kanban-column.drop-target`, `.app-card.dragging` | Both states are live. The handle starts the drag, the article gets a dashed border and the destination column gets an indigo border and fill. Moved a saved application to Applied in light mode and back to Saved in dark mode. Checked the destination card, saved status and removal of the transient styles. |
| `.preparation-plan` | Both the optimizer and roadmap mount this wrapper. Shared grid and fieldset rules already contain the budget controls at 360px. A 104-character unbroken project title did overflow its disclosure at 390px. Restored inherited wrapping on the wrapper. Exercised the learning-mode select, custom estimate, calculation, task progress and roadmap generation. |
| `.plan-summary` | No current React component emits this class. Roadmap metrics mount in `.grid-3` using `.metric` cards, so the retired selector was left out. |
| `.result-hero .hero-grid` | The two-class rule beat the mobile grid rule. Lowered the specificity of the parent qualifier. The browser checked two tracks at 1280px and 961px and one track at 960px and 390px. On narrow screens the section bars start below the score ring and fit the grid width. |

## Regression evidence

The browser smoke journey uses an isolated SQLite database and switches themes through the app’s controls. Two one-response fixtures supply a zero-question section and a long project title to the mounted components. Answer saves, submission, tracker moves and preparation actions use the local backend.

| Check | Result |
| --- | --- |
| TypeScript and Vite production build | Passed |
| Playwright browser smoke, including Phase 14C checks | Passed in light and dark themes |
| Pytest | 227 passed, 12 subtests passed, 2 optional private PDF cases skipped because their inputs were unavailable |
| Backend acceptance suites | Passed all three |
| Evaluator and Python dependency check | F1 1.0 across 18 profiles, structure and requirements each 4/4, dependencies consistent |
| Git whitespace check | Passed |

To reproduce the browser checks and save the six screenshot pairs locally, run these commands from the repository root in PowerShell.

```powershell
npm.cmd run build
$env:PLACEMENT_CSS_SCREENSHOTS = 'local_tests/phase14c'
.\.venv\Scripts\python.exe -m backend.browser_smoke
```

The captures show the section picker, selected answer and navigator, submitted answer review, active drag, preparation controls and mobile result in each theme. [Local screenshot directory](local_tests/phase14c/)
