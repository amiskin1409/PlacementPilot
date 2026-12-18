# Optional Local AI Setup (Ollama)

## Setup & Configuration

*Source: `guides/AI_SETUP_GUIDE.md`*

PlacementPilot treats AI as **optional assistance**. Deterministic rules always retain authority over skill evidence, ATS checks, eligibility, roadmap hours, and assessment grading.

## 1. Local Ollama Configuration (`qwen2.5:1.5b`)
1. Install Ollama and pull the model: `ollama pull qwen2.5:1.5b`
2. Launch PlacementPilot with Ollama enabled:
   ```powershell
   & '.\Start Placement Pilot.cmd' ollama
   ```
   This sets process-scoped environment variables:
   - `LLM_BASE_URL=http://127.0.0.1:11434/v1`
   - `LLM_MODEL=qwen2.5:1.5b`

## 2. Where Local AI Assists
- **Résumé Summary Suggestion (`POST /api/profile/summary-suggestion`):** Selects 1–2 existing reviewed résumé lines by index (never invents text, numbers, or employers; requires student approval).
- **Bullet Polish (`POST /api/ai/polish`):** Selects from locally generated wording edits by index.
- **JD Requirement Hints (`POST /api/ai/requirements`):** Extracts verbatim skill spans from job descriptions, maps them to canonical catalogue skills, and places unmapped phrases under manual review (`uncertain`).
- **Learning Ranking (`POST /api/ai/learning`):** Ranks an existing planner shortlist by index while the planner retains authority over hours and readiness.
- **Interview Coaching (`POST /api/interview/feedback`):** Selects a coaching hint linked to missing STAR elements and reviewed target requirements.

## 3. Privacy & Reliability Guarantees
- Loopback endpoints (`127.0.0.1`) bypass environment proxies and never send ambient cloud keys.
- Prompts never send contact details or raw résumé text when index selection suffices.
- Bounded rate limits (12 calls/session, 60/min/process, 20s timeout) and automatic fallback to deterministic rules if Ollama is stopped, unreachable, or returns invalid JSON.

## AI Evaluation Notes

*Source: `development/AI_EVALUATION_REPORT.md`*

Used synthetic reviewed statements, mocked provider responses and offline browser tests. The previous summary probe accepted an unsupported claim about leading 54 engineers for four years. A numeric summary raised an AttributeError. The new summary contract accepts one or two unique, in-range integer indices and renders the corresponding reviewed statements locally. Both earlier response shapes now result in no suggestion. No provider-generated narrative enters the résumé.

| Test family | Observed behavior |
| --- | --- |
| Factual equivalence | Ten changed claims were rejected, covering metrics, employment, technologies, qualifications, certification, features, deployment, leadership, results and achievements. |
| Qualifiers and instructions | Negated, aspirational, future and instruction-like inputs in the fixtures retained their wording. A group contribution could not become a personal achievement. |
| Output contracts | Malformed summary shape, non-integer and duplicate selections, invalid indices, extra summary keys and malformed interview rankings fell back. JD suggestions require a quoted span; a waived requirement was omitted. |
| Provider reliability | A short rate-limit response retried once. A long Retry-After, an authentication error, malformed response or transport timeout fell back. No redirects are followed. Positive and negative model-selection cases used local mocks. |
| Privacy and approval | The wording path sends edit descriptors, the summary path sends categories and lengths, and coaching prioritization sends local hints. The local technical/behavioral rubric reads the answer. Only the JD extraction path needs redacted clause text. Test and browser outputs confirm the master remained unchanged. |

Reference tests are in backend/test_final_sprint.py, backend/test_resume_parsing.py, backend/test_phase4.py, backend/test_phase9.py and backend/test_audit.py. These deterministic cases establish behavior on the supplied fixtures. They do not measure provider accuracy on real students, certify arbitrary text, or establish employer hiring outcomes.
