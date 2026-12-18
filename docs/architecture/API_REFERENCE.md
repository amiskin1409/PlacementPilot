# API Reference

## Endpoint Summary

*Source: `guides/API_REFERENCE.md`*

All endpoints are served under `/api/*` by `backend/main.py` and `backend/routes/*.py`. Authenticated routes require the `pp_session` HTTP-only cookie.

| Group | Key Endpoints |
|---|---|
| **Auth & Account** | `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/logout`, `DELETE /api/account`, `GET /api/workspace`, `GET /api/health` |
| **Résumé & Targets** | `POST /api/upload`, `POST /api/documents/text`, `PUT /api/profile`, `POST /api/parse/resume`, `POST /api/parse/target`, `POST /api/profile/summary-suggestion` |
| **Analyses & Export** | `POST /api/analyses`, `GET /api/analyses/{id}`, `PATCH /api/analyses/{id}`, `GET /api/analyses/{id}/insights`, `POST /api/analyses/{id}/simulate`, `GET /api/analyses/{id}/resume.pdf`, `POST /api/analyses/{id}/approved-exports` |
| **Roadmap & Prep** | `POST /api/analyses/{id}/roadmap`, `GET /api/analyses/{id}/roadmap`, `GET /api/analyses/{id}/preparation`, `POST /api/analyses/{id}/preparation` |
| **Practice & Interview** | `GET /api/practice/meta`, `POST /api/practice/attempts`, `PUT /api/practice/attempts/{id}/answers`, `POST /api/practice/attempts/{id}/submit`, `GET /api/interview`, `POST /api/interview/feedback`, `POST /api/interview/sessions` |
| **Jobs & Tracker** | `GET /api/jobs`, `POST /api/jobs/refresh`, `POST /api/jobs/import`, `POST /api/jobs/{id}/save`, `POST /api/jobs/{id}/analysis`, `GET /api/tracker`, `POST /api/tracker`, `PATCH /api/tracker/{id}`, `GET /api/dashboard` |
| **Optional AI** | `GET /api/ai/status`, `POST /api/ai/polish`, `POST /api/ai/requirements`, `POST /api/ai/learning` |

See `docs/API_DOCUMENTATION.md` for full payload schemas.

## Detailed API Documentation

*Source: `API_DOCUMENTATION.md`*

Start the local app and open /docs for the interactive OpenAPI specification. Sign in to use private endpoints. Requests that modify an existing analysis include its current revision. A stale revision returns a conflict. Existing routes are summarized in the README.

| Route | Input | Result |
|---|---|---|
| POST /api/parse/target | raw notice text | Editable required, preferred, eligibility, responsibilities and deadlines |
| POST /api/analyses/{id}/simulate | Skill-to-level mapping (mention or project) and optional comparison_role | Current and projected readiness, remaining gaps and estimated hours |
| POST /api/ai/requirements | Up to 12 review clauses of at most 500 characters each | Grounded suggestions or labelled offline/fallback response |
| GET /api/skills | None | Versioned catalogue records with stable IDs, aliases, categories and related skills |
| GET /api/analyses/{id}/insights | Owned analysis ID | Keyword fit, optional readiness, normalized components, rows and project evidence |
| GET /api/analyses/{id}/review | Owned analysis ID | Versioned review, explanations and suggested résumé |
| POST /api/interview/feedback | answer string, 10–4000 characters | Detected structure and suggestions for context, action and outcome |
| POST /api/ai/polish | One to twelve lines of up to 4000 characters each | Locally grounded wording alternatives and provider status |
| DELETE /api/account | Current password | Removes the signed-in account and its private records in one transaction |

A missing target group returns null coverage. A provisional skill identity belongs to a reviewed requirement. The project evidence collection links skills to quotations, source lines and any detected measurements. All values describe the saved snapshot. Simulation reads an owner-scoped snapshot and applies assumptions in memory. Uncertain requirement clauses are available for student review.
