# Architecture

PlacementPilot uses React and TypeScript for the browser client, FastAPI for the authenticated API, and SQLAlchemy for relational storage. SQLite is the default local database. PostgreSQL configuration is available in compose.yaml. Documents stay in the signed-in workspace. Database IDs and revisions tie a review to the source used to compute it.

```mermaid
flowchart LR
  Upload[PDF, DOCX or pasted text] --> Parse[Extract text and sections]
  Parse --> Review[Student reviews master profile]
  Notice[Notice or role template] --> Target[Student reviews requirements]
  Review --> Snapshot[Owned analysis snapshot]
  Target --> Snapshot
  Taxonomy[Versioned taxonomy] --> Match[Skill and evidence matching]
  Snapshot --> Match
  Match --> Analysis[Coverage, readiness and source excerpts]
  Analysis --> Roadmap[Study plan and project suggestions]
  Analysis --> Export[Reviewed edits and PDF]
  Analysis --> Simulation[Read-only readiness simulation]
  Review --> Roles[Rank role packs]
```

backend/catalog.py resolves aliases and loads structured data. backend/evidence.py segments text and computes exact evidence. backend/match.py combines the results and exposes project excerpts. backend/review.py builds the draft. The optional language model can select local edits through backend/llm.py. frontend state changes send API requests through src/api.ts. The compiled client and API share an origin in backend/serve.py.
