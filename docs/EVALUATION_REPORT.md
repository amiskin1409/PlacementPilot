# Evaluation

Eighteen hand-labelled synthetic snippets in `backend/evaluate.py` cover graduate software development, retrieval, agents, analytics, data engineering, operations, security, mobile development, contact-only profiles, unfamiliar tools, abbreviated headings, spelling variants, `NoSQL`, the ambiguous verb "go", a `Go` list item, `MCP`, dates/versions and a framed requirement. Each example supplies the target terms and the labelled subset visible in the text.

| Target skill presence | Baseline 0112434 | Current |
|---|---:|---:|
| Profiles | 18 | 18 |
| True positives | 22 | 25 |
| False positives | 5 | 0 |
| False negatives | 3 | 0 |
| Precision | 0.815 | 1.000 |
| Recall | 0.880 | 1.000 |
| F1 | 0.846 | 1.000 |

Two additional labelled tasks were added and report their own accuracy:

| Task | Cases | Correct | Accuracy |
|---|---:|---:|---:|
| Project-title structure (subtitle, bare stack, two projects, dash titles) | 4 | 4 | 1.000 |
| Requirement extraction (nine-skill JD, alternatives, unknown prose, waived) | 4 | 4 | 1.000 |

The same fixtures and skill-row interface were used for both runs. The baseline differed on retrieval, mobile, contact-only, abbreviation, Go prose and MCP cases. The fixtures were written for this change. They are too small and too targeted to estimate performance on unseen résumés, and the 1.000 figures are not a general accuracy claim. The evaluation covers presence of specified skills and structural parsing, not PDF reading order, hiring outcomes or factual correctness of candidate claims. No live AI model was evaluated.

Run `python -m backend.evaluate` to repeat the current measurement.
