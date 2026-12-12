# Scoring methodology

The Analysis screen displays target keyword coverage and evidence-based readiness. Required and preferred keyword groups have relative weights of 3 and 1. An omitted group contributes no weight. A missing mandatory skill stays in its group denominator. An explicit "Python or Java" requirement occupies one slot, and the source text is preserved.

## Evidence, not proficiency

Every evaluated skill carries an evidence level from 0 to 4. It measures strength of proof, not how skilled the candidate is, and a repeated mention never raises it:

- **0 No evidence** — not found.
- **1 Listed** — only in a skills list or summary.
- **2 Associated** — in a project, experience or education section without a concrete activity (for example a bare stack line).
- **3 Demonstrated** — named inside a concrete activity.
- **4 Detailed evidence** — demonstrated with a contextual measurement (users, latency, percentage, scale) or a repository link. Dates, versions and registration numbers do not count.

Each row also reports its provenance: the excerpt, the source section, the project title when relevant, and whether the evidence is `source text`, `student confirmed` or `none`.

Raw points remain 1 for a named concrete project, education or work activity, 0.5 for a mention, and 0 for an absent skill; student confirmations carry their own source label. Related credit equals the strongest supported neighbour multiplied by its relationship weight, capped at 0.9. It contributes to coaching evidence and cannot satisfy an exact keyword requirement.

## Readiness

Readiness weights mandatory evidence at 55, preferred evidence at 15, required keyword coverage at 10, distinct relevant projects at 15 and résumé format at 5. Each distinct project with a demonstrated target skill contributes 50 project points, capped at 100. The top five roles are ordered by readiness. The full comparison retains keyword coverage for compatibility.

Only components that apply are included. Each remaining weight is divided by the sum of the applicable weights, so an absent optional group cannot inflate or deflate the result. A missing required skill always stays in the denominator. When no requirement group exists, readiness is unavailable and the API returns `readiness: null` with `readiness_insufficient: true` rather than a fabricated zero. The breakdown reports both the original weight and the renormalised share.

The simulator applies hypothetical mention or demonstrated-project credit in the backend matching engine. The résumé format score stays fixed. The calculation returns current and projected readiness, gain, keyword coverage, remaining gaps and a study-time estimate from roadmap resources. An optional second role uses the same assumptions. No scenario is written to the profile or analysis. Study time is a planning estimate and hiring outcomes are unmeasured.
