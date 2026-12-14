# OpenCode final handover

Start in the existing working tree on main. Check FINAL_DEVELOPMENT_STATUS.md and git status before editing. Preserve the uncommitted Phase 5–10 and final-sprint files. The exact staging block in RELEASE_CHECKPOINT_QA.md includes this final sprint. Review changes since this checkpoint before staging. Commit and push remain owner decisions.

**Completed engineering.** Optional AI task routing and bounded transport live in backend/llm.py; source-bound editing and approval in backend/grounded_wording.py, backend/evidence.py, backend/review.py, backend/routes/ai.py and src/pages/Analysis.tsx. Interview caching, coaching and rendering are in backend/routes/interview.py, backend/interview_prep.py, backend/interview_rubrics.py and src/pages/Interview.tsx. Request limits live in backend/body_limit.py and backend/main.py. Read SECURITY_AUDIT_REPORT.md and PERFORMANCE_REPORT.md before modifying these paths.

**Contracts.** No migration was added after 014. Existing routes and revision-based approval remain in use. Interview feedback adds provider, technical, relevance and explanation fields. Summary suggestions retain text and approval metadata and expose source pairs. Review cache format is 12. Health exposes ai_version=2. The live working preview is on 8013 with separate local sign-up. Keep scores deterministic, require review for factual changes, use the owning target/revision and retain immutable historical export bytes. Never convert study tasks or interview feedback into verified résumé claims.

**Remaining routine tasks, in order**

1. In src/pages/Dashboard.tsx and relevant page components, improve hierarchy, loading/error states, keyboard focus, form labels and screen-reader announcements. Preserve target navigation and the established theme.
2. Exercise desktop and narrow mobile screens for preparation, editor, tracker and interview. Correct verified layout problems. Preserve the existing role filters and evidence cards.
3. Audit the curated learning-resource URLs against their intended official destinations. Record offline or inaccessible entries for follow-up. Leave external vacancy integrations disabled.
4. Verify the existing manual project ordering, section checkboxes, standard/compact layouts and frozen exports before adding any UI around them. Additional templates or DOCX are optional. A new renderer needs extracted-content, ownership and reproducibility tests.
5. Prepare deployment configuration and a concise runbook only when the deployment environment is known. Actual deployment, TLS/secure-cookie decisions and live integrations require owner authorization and Codex review.

**Known limits and review gates.** Free-form technical answers without a reference rubric get coaching and human-review guidance. The optional provider only selects approved local choices; live model usefulness remains unmeasured. Rate budgets/caches are per process. SQLite/Chrome were verified; PostgreSQL, live provider, distributed limits and production sizing were not. 8010/8012 are older backends.

During implementation run focused tests. At the handoff boundary run backend.acceptance, backend.acceptance_v2, backend.acceptance_v3, pytest -p no:cacheprovider -rs, backend.evaluate, npm.cmd run build, pip check and backend.browser_smoke using the existing virtual environment and disposable data. Current benchmark is **218 passed, two optional skips**. Final Codex review is needed for changes to evidence, approvals, scoring, schemas, model egress, authentication or generated document contents. Do not push, contact employers or transmit real résumés to external services.
