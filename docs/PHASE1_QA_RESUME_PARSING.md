# Phase 1 QA report · student résumé parsing

Baseline inspected: `ce0adb0ce4f49d0c66b12816988e5078dbe8ca34`. The final checkout incorporates the concurrent local Phase 1 commit `a044f5a` and follow-up fixes verified against the actual candidate PDF. The private input was read from outside the checkout. Tests use temporary databases.

## Reproduction and results

| Defect | Baseline and root cause | Change and observed result |
| --- | --- | --- |
| Education grouping | The PDF paints a degree line last, below the certificates in the content stream. Its visual baseline actually matches the date beside the first institution. | Group positioned text by visual row and split independent cells. Two institutions now have their respective qualification, location, dates and academic mark. The degree and CGPA belong to the first institution. The second retains its percentage and month-to-month date range. |
| Coursework | A heading alias redirected coursework to education. The upload schema exposed only lists of lines. | A separate coursework section preserves the four subjects actually listed. A coursework mention supplies academic knowledge. It cannot satisfy the concrete-project test. |
| Skill normalization | Token scanning missed three misspellings. Database matching tolerated typos through a different path. Capitalization of FastAPI and Flask and recognition of C/C++ already worked in the baseline scanner. | Catalogue aliases and explicit-list normalization produce FastAPI, scikit-learn, SQLite, PostgreSQL, Flask, C and C++. Matching accepts saved historical spellings. The source extraction retains the uploaded spellings. |
| Joined words | Text-run extraction omitted word boundaries within a run and could not put separately painted lines back into their rows. | Font-relative character gaps recover the reported bullet, including the spaces after “Implemented”, around “including”, and within “historical performance tracking”. Multiline continuation and hyphenation are handled after reading order. The three projects retain separate titles, three stacks and four bullets apiece. |
| Certifications | Certificate headings mapped to achievements. A title and its following issuer/date line could become separate entries. | Two credential records have their respective titles, issuers and issue dates. The degree and academic marks are outside both records. Same-line and multiline issuers have separate regressions. |
| Skill classification | The existing catalogue and evidence levels supported individual matches, but the reviewed upload lacked a categorized inventory and mixed source spellings. | The structured view groups six requested areas. Separate listed, project-stack and demonstrated lists preserve the source of each claim. A stack alone cannot establish implementation. |
| Summary and experience | The parser started in summary mode, collecting contact/header lines there. An empty professional-experience list had little explanation. | The candidate's header, empty summary and empty experience are distinct. The review displays an experience empty state. All three academic projects stay under projects. Optional summary suggestions require approval. |

## Verification

- Full pytest suite with the private PDF enabled: **43 passed, 0 failed, 0 skipped**, plus 12 passing subtests. Synthetic fixtures cover the delayed PDF paint order, two institutions, multiline issuer/date pairs, coursework, spelling variants and evidence classifications.
- Acceptance V1, V2 and V3: **3 suites passed**. These exercise deduplication, reviewed-profile persistence, role ranking, selectable PDF export, authentication and cross-account isolation.
- Playwright production-client smoke: **1 passed** with the private PDF and the synthetic upload. Zero transport failures and page exceptions. The signed-out bootstrap produced its expected 401 and one console error.
- Production TypeScript/Vite build passed. The project environment's pip dependency check reported zero broken requirements.
- The upload handler was exercised with the real PDF. The original extraction and spatially reconstructed text are separate response fields; reviewed sections drive the stored structured details. No private PDF is required in CI.

## Modified file locations

Line numbers refer to the verified working tree.

| Area | Files and entry points |
| --- | --- |
| Reading order and words | `backend/documents.py:89` fallback segmentation, `:108` spatial rows, `:125` reviewed extraction. `backend/data/common_words.txt:1` fallback vocabulary. |
| Sections and evidence | `backend/evidence.py:18` headings, `:135` section parsing, `:304` skill evidence, `:558` education, `:588` certifications, `:629` skill inventory, `:658` optional summary and `:708` structured details. |
| Skill identity and matching | `backend/catalog.py:155` matching, `:265` groups, `:269` normalization. `backend/data/skills.json:134` database aliases, `:3377` developer tools, `:3436` scikit-learn. `backend/match.py:193` recognized headings. |
| API and export | `backend/main.py:227` upload, `:240` reviewed profile, `:260` suggested summary, `:393` PDF. `backend/review.py:197` draft sections, `backend/routes/review.py:27` exported sections. |
| Frontend | `src/api.ts:13` structured profile type, `src/pages/Prepare.tsx:55` structured reading and `src/components.tsx:219` section editor. |
| Verification | `backend/test_resume_parsing.py:26` synthetic PDF, `:50` private upload, `:63` onward semantic regressions. `backend/acceptance.py:115`, `backend/acceptance_v3.py:156` and `backend/test_audit.py:118` cover the revised header and coursework contracts. |
| Dependencies | `requirements.txt:9`, `requirements.lock.txt:20` (pdfminer.six and its dependencies). |

## Limits

The real document is a selectable-text, single-page PDF. Complex tables, rotated pages, scans and ambiguous unpositioned text can require manual review. The parser can recover a misplaced line when spatial evidence survives. An unpositioned degree following multiple schools may still need reassignment. The original field preserves source text; the service does not archive the uploaded PDF binary. Evidence levels describe what the résumé supports. They do not independently verify proficiency. Live AI, a hosted deployment and PostgreSQL were outside this run.
