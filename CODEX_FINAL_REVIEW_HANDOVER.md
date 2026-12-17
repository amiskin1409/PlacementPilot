# Phase 14 engineering handover

The release candidate is based on `fad397a`. The frontend adds Light, Dark and System themes, persistent sidebar preferences, Lucide navigation and metric icons, a password visibility control and loading skeletons. Phase 14C corrected primary-action contrast, practice and tracker feedback, preparation wrapping and the mobile results layout.

## Verification record

The Phase 14C production build and both browser smoke runs passed. The recorded backend regression result is 227 tests and 12 subtests passed, with two optional private-PDF tests skipped. The three acceptance suites, evaluator, dependency check and whitespace check passed. The earlier Phase 14B measurements are historical. [Phase 14C findings and reproduction](PHASE_14C_CODEX_REVIEW.md)

## Release decision and next phase

Use the explicit file list and clean-install results for the release decision. The Phase 15 proposal covers optional integrations and preserves the offline workflow. [Release readiness](PHASE_14_RELEASE_READINESS.md) · [Phase 15 plan](PHASE_15_IMPLEMENTATION_PLAN.md)
