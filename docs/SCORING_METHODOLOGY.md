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

Phase 3.1 uses the existing technical component ratios of 55 mandatory evidence, 15 preferred evidence, 10 supported mandatory keyword coverage and 15 project relevance. For a complete role pack, divide the weighted sum by 95. A keyword contributes to readiness when it also has direct evidence such as a reviewed skill listing. The ATS-style estimate retains its independent keyword and format checks. Ties use the fraction of mandatory slots without direct evidence, then the stable role ID.

Each pack identifies work that characterizes the role in its projectFocus field. A project qualifies by demonstrating at least one focus skill. A custom target falls back to its mandatory skills when its mandatory set differs from every catalogue pack. The project component uses up to two distinct project titles. Each earns up to 50 points multiplied by the share of mandatory slots it demonstrates. A single basic implementation receives half of that credit. Multiple distinct claims covering multiple slots, or a qualifying measurement on an implementation claim, earn full depth credit. The highest contributor is selected first, and its claims are excluded when evaluating the second. Alternatives count once. Presentation, preferred-only overlap and stack listings earn zero project points.

Only components that apply are included. Each remaining weight is divided by the sum of the applicable weights, so an absent optional group cannot inflate or deflate the result. A missing required skill always stays in the denominator. When no requirement group exists, readiness is unavailable and the API returns `readiness: null` with `readiness_insufficient: true` rather than a fabricated zero. The breakdown reports both the original weight and the renormalised share.

The simulator applies hypothetical mention or demonstrated-project credit in the backend matching engine. The résumé format score stays fixed. The calculation returns current and projected readiness, gain, keyword coverage, remaining gaps and a study-time estimate from roadmap resources. An optional second role uses the same assumptions. No scenario is written to the profile or analysis. Study time is a planning estimate and hiring outcomes are unmeasured.

## Phase 4 · Target-specific ATS estimate

Canonicalize the reviewed slots and score each OR group once. For each present requirement group, divide the number of slots containing an affirmative name or alias by the number of slots. Combine the unrounded percentages with relative weights 3 for mandatory and 1 for preferred, omitting absent groups. Round the result to the nearest integer, with exact halves rounded to even. Format is the rounded percentage of checklist weight passed. The target estimate is the equally weighted mean of these two rounded components, rounded by the same rule. Deductions shown for individual checks are shares of their own group.

An empty technical target has no target estimate or evidence-based readiness. The API retains the format-only checklist score for existing consumers and exposes the nullable target estimate separately. Eligibility conditions and topic-scoped practice counts have zero weight. Source-backed semantic evidence can increase readiness even when an exact keyword is absent.
