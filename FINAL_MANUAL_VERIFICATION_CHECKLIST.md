# Final manual verification checklist

Use this before showing the workspace to a student or reviewer. Automated results are in `PHASE_12_QA_REPORT.md`; this list covers the judgement calls a person should make.

## Before you start

- [ ] Stop the running PlacementPilot server with Ctrl+C in its own terminal.
- [ ] Copy `placement-local.db` and any `-wal` / `-shm` files to a backup folder.
- [ ] Run `npm.cmd run build`.
- [ ] Start with `Start Placement Pilot.cmd` (or the manual uvicorn command in `docs/DEPLOYMENT_GUIDE.md`).
- [ ] Open <http://127.0.0.1:8010/api/health> and confirm `ok` and the expected versions.
- [ ] Use a synthetic or personal test account, never someone else's résumé.

## Shell and navigation

- [ ] The sidebar groups read Overview, Prepare, Practise and Apply, and the active page is visibly marked.
- [ ] On a narrow window, the menu button opens the sidebar; Escape, the backdrop and choosing a page close it.
- [ ] Press Tab once after loading: the **Skip to content** link appears, and Enter moves focus into the page.
- [ ] Changing pages updates the browser title and scrolls to the top.
- [ ] Sign out and back in with the same account; the workspace returns.

## Prepare and analysis

- [ ] Paste or upload a résumé, review every extracted section, then save.
- [ ] Add a missing project detail and confirm it appears in the saved profile.
- [ ] Choose a role template or paste a notice, review the requirements, and compare.
- [ ] Required, preferred and responsibility coverage all show a source excerpt or a clear empty state.
- [ ] Record one evidence correction and confirm the analysis revision changes.

## Résumé export controls

- [ ] Open **Analysis → Tailored résumé**.
- [ ] With more than one project, use **Move up** and confirm the preview order changes.
- [ ] Clear and restore section checkboxes; the preview and PDF selection follow.
- [ ] Select **Standard**, **Compact** and **Professional**; each download is a readable, selectable-text PDF.
- [ ] Download the same approved selection twice and confirm the second download is identical bytes.
- [ ] Change an approval after exporting, reopen the old export from the tracker/history, and confirm its PDF did not change.
- [ ] Confirm the master résumé order and wording did not change.

## Dashboard and schedule

- [ ] The hero names the next unfinished step and its button goes to the right page.
- [ ] The journey strip marks completed and current steps.
- [ ] The **Next up** panel shows application deadlines and planned mock interviews together, with overdue items marked.
- [ ] With nothing scheduled, the panel shows guidance and a working action.
- [ ] The roadmap panel shows either the current plan or an actionable empty state.

## Responsive and keyboard pass

Check widths 360, 390, 768, 1280 and 1440 (browser device toolbar):

- [ ] No horizontal page scrolling on Dashboard, Prepare, Analysis, Roadmap, Practice, Interview, Jobs or Tracker.
- [ ] Long project excerpts and the approved-PDF comparison table scroll inside their own container.
- [ ] The tracker kanban stays usable: cards can be moved with the status menu (drag is optional).
- [ ] Practice answer options and the timer remain reachable without zooming.
- [ ] Buttons, links, inputs and the menu show a visible focus ring.
- [ ] Screen-reader loading text is announced once and errors use an alert.

## Feature spot checks

- [ ] Practice: start a timed test, submit, and see a score and topic breakdown.
- [ ] Interview: open the prep pack, add a planned session with a date, check the answer-structure feedback.
- [ ] Jobs: filter by role, open a listing's official page, save one, and confirm it appears in the tracker.
- [ ] Tracker: change a stage, add a next step and date, then confirm the dashboard schedule updates.
- [ ] Roadmap: mark one step done and confirm progress changes on the dashboard.

## Learning resources

- [ ] Open a sample of roadmap resources and confirm each lands on the named platform.
- [ ] Re-check `https://www.tableau.com/learn/training` in a normal browser; it returned 403 to the automated URL audit.
- [ ] The Spring microservices resource now points to `https://spring.io/microservices`.

## Deployment and data safety

- [ ] The app starts with no AI key and no job-provider key; reviews still work offline.
- [ ] `COOKIE_SECURE=true` is configured before any HTTPS deployment.
- [ ] Backups restore: stop the app, replace the database with the backup, start, and sign in.
- [ ] Docker/PostgreSQL is treated as unverified until `docker compose up --build` is run and the same smoke path passes.

## Sign-off

- Tester:
- Date:
- Build commit / working tree:
- Browser and OS:
- Result: pass / pass with notes / fail
- Notes and screenshots:
