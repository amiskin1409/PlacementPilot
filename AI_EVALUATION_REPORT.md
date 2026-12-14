# AI evaluation

Used synthetic reviewed statements, mocked provider responses and offline browser tests. The previous summary probe accepted an unsupported claim about leading 54 engineers for four years. A numeric summary raised an AttributeError. The new summary contract accepts one or two unique, in-range integer indices and renders the corresponding reviewed statements locally. Both earlier response shapes now result in no suggestion. No provider-generated narrative enters the résumé.

| Test family | Observed behavior |
| --- | --- |
| Factual equivalence | Ten changed claims were rejected, covering metrics, employment, technologies, qualifications, certification, features, deployment, leadership, results and achievements. |
| Qualifiers and instructions | Negated, aspirational, future and instruction-like inputs in the fixtures retained their wording. A group contribution could not become a personal achievement. |
| Output contracts | Malformed summary shape, non-integer and duplicate selections, invalid indices, extra summary keys and malformed interview rankings fell back. JD suggestions require a quoted span; a waived requirement was omitted. |
| Provider reliability | A short rate-limit response retried once. A long Retry-After, an authentication error, malformed response or transport timeout fell back. No redirects are followed. Positive and negative model-selection cases used local mocks. |
| Privacy and approval | The wording path sends edit descriptors, the summary path sends categories and lengths, and coaching prioritization sends local hints. The local technical/behavioral rubric reads the answer. Only the JD extraction path needs redacted clause text. Test and browser outputs confirm the master remained unchanged. |

Reference tests are in backend/test_final_sprint.py, backend/test_resume_parsing.py, backend/test_phase4.py, backend/test_phase9.py and backend/test_audit.py. These deterministic cases establish behavior on the supplied fixtures. They do not measure provider accuracy on real students, certify arbitrary text, or establish employer hiring outcomes.
