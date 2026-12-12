# API documentation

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
