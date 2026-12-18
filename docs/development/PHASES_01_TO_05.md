# Development Phases 1–5: Resume Parsing, Career Readiness & ATS

## Phase 1 — Resume Parsing QA

*Source: `PHASE1_QA_RESUME_PARSING.md`*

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

## Phase 3 — Career Readiness & Role Calibration

*Source: `development/PHASE_3_QA_REPORT.md`*

## Phase 3.1 calibration · 13 December 2026

### Findings and decisions

- **High · Format-only readiness.** Before calibration, `backend/match.py` included the format checklist as a five-point readiness component. The unrelated arts fixture scored 88 on format and zero on every technical component. Its observed readiness was exactly 4.4. Format remains visible in the résumé and ATS checks. Its career-readiness contribution is now zero.
- **High · Project relevance.** The previous project formula awarded 50 points per distinct project title with any demonstrated target skill, including preferred tools. A Python directory and a room-booking API reached 100 project points for Applied AI Engineer without model work. The replacement uses the pack’s project focus, mandatory coverage, distinct implementation claims and evidence depth.
- **Medium · Broad packs.** Applied AI previously required Python, evaluation and API design, with model work only preferred. The web-only fixture scored 56.1 for Applied AI and 30.2 for AI Engineer. Applied AI now requires a predictive or language-model capability and a delivery interface. ML Engineer emphasizes preparing inputs, training and evaluating models. Docker and SQL are preferred. General backend and mobile packs now ask for one implementation stack. Software Engineer accepts one language and requires testing. Cloud Engineer accepts one provider and treats Terraform as preferred. Java Backend, AI Engineer and Python Developer retain their existing mandatory slots. Slot count alone did not explain the inflated results.
- **Medium · Algorithms.** The catalogue token matcher credited the noun in “supervised learning algorithms.” Context checks now suppress that use for general Algorithms. Implementing a named search procedure can supply demonstrated evidence, and DSA coursework supplies academic evidence. Correct coding-practice answers remain scoped to their original question topics and are displayed separately on relevant roles.
- **Medium · Verification visibility.** Each mandatory slot now appears in exactly one primary group. The interface shows all five group counts plus the total awaiting verification. The total combines associations, academic/listed claims and indirect clues. A PostgreSQL or query clue can flag SQL for verification while earning zero direct SQL evidence. A demonstrated SQL query can satisfy it.
- **UI · Excerpt overflow.** Evidence cards now permit their grid content to shrink, and quotations wrap long tokens. The Chrome test expands a real evidence card and inserts a long sentence with a 250-character unbroken token. It checks the quote’s own width and the complete page at 390 and 1280 pixels.

### Formula and scoring boundaries

For a complete pack, readiness is **(55 × mandatory direct evidence + 15 × preferred direct evidence + 10 × supported mandatory keyword coverage + 15 × project relevance) / 95**. Each input is a percentage. The four existing technical weights retain their relative importance. Missing groups are omitted and the denominator is adjusted. A header-only keyword can contribute to the independent ATS coverage but earns zero technical readiness. A role with no applicable requirements returns unavailable readiness.

Each project must demonstrate at least one focus requirement or focus alternative in the catalogue below. For a custom target with a different mandatory set, any reviewed mandatory slot can establish relevance. Within a qualifying project, count each demonstrated mandatory slot once. One alternative satisfies one slot. Contribution equals **50 × demonstrated mandatory fraction × depth**, with depth 0.5 for a basic claim and 1 for either a contextual implementation measurement or multiple distinct claims covering multiple slots. Select the strongest contributor, remove its claims from consideration, then evaluate a second distinct title. Identical titles merge, and copied claims and repeated words do not earn another contribution. A linked stack or preferred tool can remain visible as supporting context with zero project points. Each displayed project shows its credited points.

Missing and indirect-only slots receive zero direct evidence. Listed, associated and academic evidence retain half credit. A demonstrated implementation retains full credit. Ranking uses the backend readiness value for all views. Equal scores use the fraction of mandatory slots without direct evidence, then the stable role ID. This avoids a tie advantage for packs simply because they contain fewer requirements. The caching version changed with the scoring rules.

### Before and after on controlled profiles

Each cell gives **previous readiness → calibrated readiness**. The web fixture implements a Python directory and a REST booking API. The ML fixture trains and evaluates a forecasting model and implements a serving endpoint. The Java fixture builds a Spring Boot lending service with REST endpoints and SQL queries. The fixtures are in `backend/test_phase31.py`.

| Role | Web projects | Model project and serving | Java service |
|---|---:|---:|---:|
| Applied AI Engineer | 56.1 → 31.6 | 66.1 → 80.6 | 26.9 → 14.5 |
| AI Engineer | 30.2 → 22.8 | 82.7 → 78.1 | 1.1 → 0.0 |
| Java Backend Engineer | 24.8 → 18.1 | 1.1 → 0.0 | 73.6 → 76.3 |
| Backend Developer | 30.2 → 18.1 | 13.5 → 18.1 | 35.2 → 38.2 |
| Software Engineer | 10.7 → 16.2 | 1.1 → 14.5 | 21.6 → 18.0 |
| Python Developer | 30.2 → 24.1 | 42.7 → 29.4 | 13.5 → 5.3 |
| ML Engineer | 24.8 → 17.1 | 41.1 → 52.0 | 24.8 → 2.3 |

Applied AI project credit changed from 100 to 0 for the web fixture and from 100 to 43.8 for the ML fixture. The Java service earned 50 Java Backend project points across four demonstrated mandatory slots in one project. A separate test reached 100 with two distinct detailed implementations covering all target slots. The 88-format unrelated fixture now earns zero readiness for **every one of the 37 packs**.

### Catalogue review

These are entry-level preparation targets for the role variants described by the project. Mandatory means the skill contributes to the technical baseline. Academic familiarity and project implementation can therefore earn different credit for the same requirement. The word **or** marks interchangeable alternatives in one slot. The project-focus column specifies which implementation evidence qualifies a project for scoring. For Applied AI, Model Serving can qualify independently within its delivery slot, while generic API design alone cannot.

| Role | Mandatory requirement and reason | Preferred requirements | Project focus |
|---|---|---|---|
| Software Engineer | **Java or Python or C++ or JavaScript or C# or Go** — implement a feature in one general-purpose language<br>**Data Structures** — choose a suitable representation for data<br>**Algorithms** — reason about a procedure and its cost<br>**Testing** — check behavior and regressions<br>**Git** — collaborate on versioned code | OOP, SQL, DBMS, System Design, REST APIs, Operating Systems, Computer Networks, Docker, Linux | Java or Python or C++ or JavaScript or C# or Go, Data Structures, Algorithms, Testing |
| Java Backend Engineer | **Java** — implement service logic in Java<br>**SQL** — read and persist relational data<br>**REST APIs** — expose an HTTP service contract<br>**Spring Boot** — wire and run the service in this Spring-specific pack | Git, Hibernate, JUnit, Maven, PostgreSQL, Docker, Microservices | REST APIs, Spring Boot |
| Frontend Developer | **JavaScript** — implement browser interactions<br>**HTML** — structure document content<br>**CSS** — control layout and responsive presentation<br>**React or Vue or Angular** — compose an interactive component tree in one framework<br>**Git** — review and track changes | TypeScript, REST APIs, Tailwind CSS, Testing, UI/UX, Next.js | HTML, CSS, React or Vue or Angular |
| Full Stack Developer | **JavaScript or TypeScript** — implement browser-side behavior in one language<br>**React or Vue or Angular** — build the client with one component framework<br>**Node.js or FastAPI or Django or Spring Boot** — implement the service in one supported stack<br>**SQL or MongoDB** — persist application records with one data model<br>**Git** — coordinate changes across client and service | REST APIs, PostgreSQL, Docker, AWS, Testing | React or Vue or Angular, Node.js or FastAPI or Django or Spring Boot |
| Data Analyst | **SQL** — retrieve and aggregate records<br>**Excel** — inspect and reconcile spreadsheet data<br>**Data Analysis** — interpret patterns and uncertainty<br>**Data Visualization** — communicate findings visually | Python, Pandas, Power BI or Tableau, Statistics, Communication | Data Analysis, Data Visualization |
| Data Scientist | **Python** — write reproducible analysis code<br>**Statistics** — interpret variability and comparisons<br>**Machine Learning** — build a predictive baseline<br>**Pandas** — manage tabular inputs in this Python-based pack | SQL, NumPy, Data Visualization, Deep Learning, Communication | Machine Learning |
| ML Engineer | **Python** — implement a reproducible training workflow<br>**Model Training** — fit a baseline model<br>**Data Preprocessing** — prepare consistent model inputs<br>**Model Evaluation** — measure predictive errors before delivery | SQL, Docker, Pandas, NumPy, Deep Learning, Data Engineering, Git | Model Training, Data Preprocessing, Model Evaluation |
| DevOps Engineer | **Linux** — operate a runtime environment<br>**Docker** — package a repeatable workload<br>**CI/CD** — automate builds and releases<br>**Git** — version delivery configuration | Kubernetes, AWS, Terraform, Python, System Design, Testing | Docker, CI/CD |
| QA Engineer | **Testing** — design repeatable checks<br>**SQL** — validate stored data for this data-backed QA pack<br>**Git** — track test assets<br>**Debugging** — isolate and reproduce defects | Selenium, Python, REST APIs, Agile, Communication, JUnit | Testing, Debugging |
| Business Analyst | **SQL** — retrieve evidence for business questions<br>**Excel** — reconcile spreadsheet records<br>**Data Analysis** — translate observations into decisions<br>**Communication** — explain requirements and findings to stakeholders | Power BI or Tableau, Statistics, Agile, Problem Solving, Data Visualization | Data Analysis, Communication |
| Generative AI Engineer | **Python** — implement the workflow<br>**Retrieval-Augmented Generation** — ground generated answers in source documents for this retrieval-oriented pack<br>**Embeddings** — represent text for retrieval<br>**LLM Evaluation** — assess answer quality and failure cases | FastAPI, FAISS, LangChain, LangGraph, Docker | Retrieval-Augmented Generation, LLM Evaluation |
| Backend Developer | **REST APIs** — define service endpoints<br>**Database Design** — model persisted entities and relationships<br>**Testing** — check service behavior<br>**FastAPI or Django or Spring Boot or Node.js** — implement the service in one backend stack | Redis, Docker | REST APIs, Database Design, FastAPI or Django or Spring Boot or Node.js |
| Python Developer | **Python** — deliver working Python modules<br>**Testing** — exercise expected behavior and edge cases<br>**Git** — maintain versioned code | FastAPI, SQL, Pytest | Python |
| Mobile Developer | **Mobile Application Architecture** — manage screens, state and lifecycle<br>**Testing** — check behavior on a device or emulator<br>**Flutter or React Native or Swift or Kotlin** — implement a client in one mobile stack | Git | Mobile Application Architecture, Flutter or React Native or Swift or Kotlin |
| Android Developer | **Android** — work with Android components<br>**Kotlin** — implement features in this Kotlin-oriented pack<br>**Mobile Application Architecture** — manage lifecycle and state | Jetpack Compose, SQLite, Testing | Android, Mobile Application Architecture |
| AI Engineer | **Python** — implement an experiment<br>**Machine Learning** — build a predictive baseline<br>**Model Evaluation** — evaluate errors on held-out inputs | PyTorch, FastAPI, Docker | Machine Learning, Model Evaluation |
| Applied AI Engineer | **Python** — implement an application workflow<br>**Machine Learning or Large Language Models** — use a predictive or language model for the task<br>**Model Evaluation** — evaluate outputs against task criteria<br>**Model Serving or API Design** — expose model functionality through serving or an application API | FastAPI, Model Monitoring | Machine Learning or Large Language Models, Model Evaluation, Model Serving |
| Agentic AI Engineer | **Python** — implement a bounded workflow<br>**Tool Calling** — invoke a tool with structured inputs<br>**Agent Orchestration** — coordinate stages and termination | LangGraph, Agent Evaluation, Human-in-the-Loop | Tool Calling, Agent Orchestration |
| LLM Engineer | **Python** — run repeatable experiments<br>**Large Language Models** — work with language-model inputs and outputs<br>**LLM Evaluation** — compare generation behavior and quality | Fine-Tuning, Quantization, Model Serving | Large Language Models, LLM Evaluation |
| RAG Engineer | **Python** — implement a retrieval workflow<br>**Retrieval-Augmented Generation** — connect retrieval to grounded generation<br>**Embeddings** — represent passages for semantic retrieval | FAISS, Reranking, Retrieval Evaluation | Retrieval-Augmented Generation, Embeddings |
| AI Research Intern | **Python** — implement a reproducible baseline<br>**Statistics** — interpret experimental variation<br>**Model Evaluation** — compare errors systematically | PyTorch, Experiment Tracking, Deep Learning | Statistics, Model Evaluation |
| NLP Engineer | **Python** — implement text processing experiments<br>**NLP** — work with language-specific inputs and tasks<br>**Model Evaluation** — evaluate task outputs against labels | Transformers, spaCy, PyTorch | NLP, Model Evaluation |
| Computer Vision Engineer | **Python** — implement image experiments<br>**Computer Vision** — process visual inputs<br>**Model Evaluation** — measure prediction errors across classes | OpenCV, PyTorch, Transfer Learning | Computer Vision, Model Evaluation |
| Data Engineer | **SQL** — query and validate records<br>**ETL** — transform source data for downstream use<br>**Data Pipelines** — connect ingestion and delivery into a repeatable workflow | Kafka, Airflow, PySpark | ETL, Data Pipelines |
| Analytics Engineer | **SQL** — implement transformations<br>**Data Warehousing** — organize analytical storage<br>**Data Modeling** — choose table grain, keys and relationships | dbt, Snowflake, Data Visualization | Data Warehousing, Data Modeling |
| MLOps Engineer | **Model Deployment** — package and release a model<br>**Model Monitoring** — observe production inputs and outputs<br>**Python** — automate model operations | MLflow, Docker, CI/CD | Model Deployment, Model Monitoring |
| LLMOps Engineer | **Model Serving** — run an inference endpoint<br>**LLM Evaluation** — regression-test model output quality<br>**LLM Observability** — track latency, usage and quality signals | vLLM, Docker, Quantization | Model Serving, LLM Evaluation, LLM Observability |
| Cloud Engineer | **Cloud Networking** — connect workloads and control network reachability<br>**IAM** — scope workload permissions<br>**AWS or Azure or GCP** — operate resources on one cloud provider | Terraform, Linux | Cloud Networking, IAM |
| Site Reliability Engineer | **Linux** — inspect service hosts<br>**Monitoring** — detect degraded behavior<br>**Distributed Systems** — reason about basic dependencies and partial failures | Prometheus, Grafana, Terraform | Monitoring, Distributed Systems |
| Cybersecurity Analyst | **Network Security** — interpret network activity<br>**SIEM** — query and triage security events<br>**Threat Modeling** — prioritize credible threats in context | Wireshark, Python, Linux | Network Security, SIEM, Threat Modeling |
| Security Engineer | **Secure Coding** — implement safe application behavior<br>**Authentication** — establish identity<br>**Authorization** — enforce access decisions independently of identity checks | Threat Modeling, OWASP, Code Review | Secure Coding, Authentication, Authorization |
| Automation Test Engineer | **Testing** — design meaningful checks<br>**API Testing** — exercise service contracts<br>**Regression Testing** — maintain repeatable regression coverage | Playwright or Selenium, CI/CD | API Testing, Regression Testing |
| Database Developer | **SQL** — implement relational queries<br>**Database Design** — design tables and constraints<br>**Transactions** — preserve correctness under concurrent or failed operations | PostgreSQL, Indexing, Query Optimization | Database Design, Transactions |
| Embedded Systems Engineer | **Embedded C** — implement firmware in C<br>**Microcontrollers** — interact with device peripherals<br>**Memory Management** — work within bounded memory | ARM, FreeRTOS, Sensors | Embedded C, Microcontrollers |
| IoT Engineer | **IoT** — connect devices and services<br>**MQTT** — publish and subscribe to device messages in this telemetry pack<br>**Sensors** — acquire and interpret device readings | ESP32, Python, Cloud Storage | MQTT, Sensors |
| Product Analyst | **Product Analytics** — define product behavior metrics<br>**SQL** — derive metrics from event records<br>**A/B Testing** — interpret controlled comparisons | Statistics, Data Visualization, Excel | Product Analytics, A/B Testing |
| UI/UX Designer | **User Research** — identify user needs<br>**Wireframing** — organize screens and interactions<br>**Prototyping** — build testable interaction prototypes | Figma, Accessibility, Usability Testing | User Research, Wireframing, Prototyping |

### Verification and limits

| Executed check | Result |
|---|---|
| `python -m backend.acceptance`, `python -m backend.acceptance_v2`, `python -m backend.acceptance_v3` | All three passed with disposable databases, including account isolation, restoring edited skills and matching scores between saved analysis and recommendation views. |
| `python -m pytest -p no:cacheprovider -rs` | 73 passed, 2 skipped. Both skips require private PDF fixtures. Phase 3.1 adds checks for neutral format, algorithm context, project duplication, evidence depth, differing mandatory counts, complete status partitions, practice topics, payment wording and score agreement across all packs. |
| Previous Phase 3 semantic regressions | Model Evaluation, API Design, Database Design, Query Optimization, Data Visualization and PostgreSQL passed. The financial transaction and SQL verification regressions passed. |
| `npm.cmd run build` and `python -m pip check` | TypeScript and Vite succeeded. No broken Python requirements. |
| `python -m backend.evaluate` | All 18 synthetic profiles matched their labels, with 24 true positives and zero false positives or missed labels. All eight structure and requirement cases passed. |
| Headless Chrome, isolated SQLite workspace | Production client, ranking/card consistency, role search, band filter, desktop/mobile overflow, upload, simulator and navigation passed. The initial signed-out workspace request returned the expected 401. |

All calibration examples are synthetic. This audit establishes deterministic behavior on the tested cases. It supplies no empirical employer acceptance rates. English semantic patterns can miss paraphrases, and edits to a copied claim beyond normalization can evade exact deduplication. Project focus is an explicit product rubric. An evidence excerpt and a correct practice answer support only the work or question recorded. The private résumé that prompted the question was unavailable.

### Phase 3.1 implementation files

- Catalogue, artifact scoring and evidence classification: `backend/data/roles.json`, `backend/data/skills.json`, `backend/catalog.py`, `backend/evidence.py`, `backend/match.py`.
- Practice evidence and presentation: `backend/routes/insights.py`, `src/api.ts`, `src/components.tsx`, `src/pages/Prepare.tsx`, `src/pages/Analysis.tsx`, `src/style.css`.
- Regressions and methodology: `backend/test_phase31.py`, `backend/test_phase3.py`, `backend/browser_smoke.py`, `docs/SCORING_METHODOLOGY.md` and this report.

---

## Historical Phase 3 results

**12 December 2026 · Local Windows checkout**

All 37 role packs now use the same readiness value in the recommendation banner, top five and searchable comparison. Tests exercised persistence through a new login and checked the same reviewed input against the standalone role analysis. The original private résumé was unavailable. The before-and-after measurements below use a synthetic profile.

## Diagnosis

Line numbers in the middle column refer to the checkout inspected before this change.

| Severity | Original location and behavior | Resolution |
|---|---|---|
| High | `backend/match.py:503` sorted the full list by keyword fit. Line 513 independently sorted the top five by readiness. `src/pages/Prepare.tsx:529` rendered readiness in the banner while line 571 rendered keyword fit on the comparison card. The band also used keyword fit. | Build and sort one list by readiness. Take the first row and first five from it. Use the same readiness for the band, card, bar and banner. |
| High | `backend/evidence.py:304` classified evidence by literal skill matching. The action list at line 64 missed engineering and evaluation verbs. The minimum length at line 175 excluded short, concrete claims. | Direct names, curated aliases and clause-scoped concepts now contribute source-backed evidence. A separate keyword field preserves the literal coverage calculation. |
| High | `backend/catalog.py:167` explicitly credited SQL for two database-product spellings. The Transactions alias in `backend/data/skills.json` accepted the unqualified plural. `backend/match.py:94` independently searched reviewed text even when the evidence evaluator had rejected a claim. | Preserve product aliases, require database context for ambiguous transaction wording and apply the same affirmative-text filter to keyword and evidence scans. |
| Medium | `backend/evidence.py:288` returned numeric evidence levels without a separate coursework classification. The catalogue placed Figma under frontend and Docker under general tools. | Retain numeric levels and add named evidence states, excerpts, sources and project references. Rebuild older profiles’ derived details on read. |
| Medium | `backend/main.py:240` persisted the edited skill lines directly. The derived inventory deduplicated names while the stored editor text could still contain duplicates. | Canonicalize explicit skill items across edited lines at save time. Preserve uploaded source and reviewed section structure. |
| Medium | `backend/data/roles.json:39` included TypeScript in both a mandatory alternative group and the preferred group. The cloud pack also repeated Terraform. Some general packs awarded multiple slots for competing tools. | Remove cross-group duplicates and group interchangeable frontend, mobile, BI and browser-testing tools. Keep Java and Spring Boot mandatory for the Java-specific pack. |
| Performance | `backend/match.py:464` reused some individual evaluations inside a ranking call. Separate dashboard and recommendation requests calculated that ranking again. `src/pages/Prepare.tsx:144` could leave the prior result visible during a new request. | Index reviewed evidence and prepare project sources for reuse across roles. Cache by account, content revision, skill version, role catalogue digest and scoring version. Clear the previous result while loading. |

The inconsistent percentages reproduced on a single fresh calculation. Stale storage was unnecessary to reproduce them.

## Reproduction and results

The fixture lists Java and Git, names one ledger project, describes engineering a PostgreSQL schema and designing RESTful APIs using Spring Boot.

| Role | Before, top five | Before, comparison | After, both readiness views | After, separate keyword coverage |
|---|---:|---:|---:|---:|
| Java Backend Engineer | 54.0% | 63.4% | 53.6% | 63.4% |
| Backend Developer | 35.2% | 33.3% | 53.6% | 33.3% |
| Full Stack Developer | 32.8% | 38.3% | 35.0% | 40.0% |

Database Design and API Design advanced from missing to demonstrated on this fixture. PostgreSQL advanced from project-associated to demonstrated. Spring Boot remained demonstrated. Backend Developer placed first under the deterministic tie rules. The student's original percentages are observations from the brief.

## Score contract

| Input | Weight | Calculation |
|---|---:|---|
| Mandatory evidence | 55% | Mean direct evidence points for mandatory slots × 100 |
| Preferred evidence | 15% | Mean direct evidence points for preferred slots × 100 |
| Required keywords | 10% | Share of mandatory slots with an affirmative name or alias |
| Relevant projects | 15% | 50 points per distinct project title with a demonstrated target skill, up to 100 |
| Résumé format | 5% | Weighted format checklist covering structure, readability and contact information |

A missing slot earns 0, listed, academic and project-associated evidence earn 0.5, and demonstrated evidence earns 1. Detailed evidence retains its legacy level 4 and the same one-point ceiling. Explicit student confirmations keep their own source label. Related-skill signals serve coaching. Only direct evidence contributes to the mandatory and preferred evidence components. An alternative group takes the strongest supported option once.

The engine normalizes applicable component weights, bounds the result to 0–100 and rounds to one decimal place. An empty résumé scores zero against a defined role. A target with no requirements has unavailable readiness. Equal readiness scores sort by fewer missing mandatory requirements, then role ID. Roadmap planning prioritizes mandatory gaps.

Target keyword coverage weights mandatory and preferred groups 3:1. The target-specific ATS estimate averages its rounded keyword and format scores. Practice reports correct, first-seen technical answers from on-time submissions by topic, separately from résumé scoring. These scores have no hiring-probability calibration.

## Semantic coverage and presentation

- Schema design actions support Database Design. Query tuning actions support Query Optimization. SQL receives a practice suggestion when only query experience is present.
- Model assessment language and combinations of evaluation metrics support Model Evaluation. Feature Engineering, Data Preprocessing, Model Training and Supervised Learning have separate identities.
- Dashboard and visualization language supports Data Visualization. Designing APIs supports API Design while REST APIs and Spring Boot retain their own evidence.
- The role explorer offers search, a readiness-band filter, keyboard-operable disclosures, contributing projects, source quotations, verification needs, mandatory and preferred gaps, improvement actions and a practice shortcut.
- The core runs locally. Practice counts are joined per authenticated request. The bounded process cache retains up to 32 ranking entries. Profile content digests also version legacy records.

## Verification

| Check | Executed result |
|---|---|
| `python -m backend.acceptance` | Passed. Account isolation, source preservation, edits, uploads and tailored PDF. |
| `python -m backend.acceptance_v2` | Passed. Roadmaps, timed attempts, jobs, tracker, interview, dashboard and offline fallback. |
| `python -m backend.acceptance_v3` | Passed. Added duplicate Python, Docker addition, Docker/Figma removal, persistence after login, ranking refresh and restoration checks. |
| `python -m pytest -p no:cacheprovider` | 58 passed, 2 private-PDF cases skipped. Quiet run also reported 12 passing subtests. |
| `npm.cmd run build` and `python -m pip check` | TypeScript and Vite passed. Python reported no broken requirements. |
| `python -m backend.evaluate` | 24 labelled positives, zero false positives and zero missed labels across 18 synthetic profiles. All four structure and four requirement cases passed. |
| Chrome through Playwright at port 8010 | Passed on a disposable SQLite database. Compared banner recommendation data, top-five text and card score, used search and band filter, expanded evidence at 390 px, exercised upload, simulator and interview flow. Zero failed transports or page exceptions. The signed-out workspace probe returned the expected 401 and produced one console error. |
| Normal local launch | After the isolated browser run, the normal application returned HTTP 200 at the root and a healthy API response on port 8010. |

The regression suite covers Java backend, Python backend, frontend, full-stack, machine learning, coursework-only, repeated keywords, financial transactions, PostgreSQL without SQL, explicit evaluation metrics, negated or aspirational wording and empty input. It checks all 37 packs for catalogue identities, overlapping options, ranking order, score bounds and agreement with individual analysis. Account, content and version changes each have cache regression coverage.

## Performance and limits

Across 20 in-process measurements on the short ledger fixture, median ranking time was 23.9 ms on cache misses and 0.012 ms on hits. These measurements exclude HTTP and JSON serialization. In the final Chrome smoke run, the role-fit request took 24 ms to response headers, upload took 23 ms, and four workspace requests had a 4 ms median. These are local observations, with no production-load claim.

Deterministic English mappings cover the tested wording. Unusual phrasing, multi-clause attribution, ambiguous metrics and extraction errors still need student review. No real student data or third-party AI service was required. The private-PDF fixtures, other browsers and concurrent production loads were outside this run.

## Files changed for this task

| Area | Files |
|---|---|
| Evidence, taxonomy and role requirements | `backend/catalog.py`, `backend/evidence.py`, `backend/data/skills.json`, `backend/data/roles.json` |
| Persistence, scoring and API | `backend/main.py`, `backend/match.py`, `backend/routes/insights.py`, `backend/routes/dashboard.py` |
| Client | `src/api.ts`, `src/main.tsx`, `src/pages/Prepare.tsx`, `src/pages/Analysis.tsx` |
| Regression coverage | `backend/test_phase3.py`, `backend/test_resume_parsing.py`, `backend/acceptance_v3.py`, `backend/browser_smoke.py`, `backend/evaluate.py` |
| Documentation | `docs/SCORING_METHODOLOGY.md`, `PHASE_3_QA_REPORT.md` |

## Phase 4 — ATS Analysis, Eligibility & Coaching

*Source: `development/PHASE_4_QA_REPORT.md`*

## Executive summary · 13 December 2026

Phase 4 exercised JD extraction, human review, target persistence, ATS arithmetic, evidence, coaching, eligibility and reanalysis in the existing FastAPI/React application. The full regression suite passed 113 tests, including 40 Phase 4 cases. Two private-PDF tests skipped. All three acceptance programs and the extended Chrome browser journey passed. All account, upload and write tests used disposable SQLite data.

The Java fixture produced **58/100 ATS and 47.4% evidence readiness**. The ML fixture produced **52/100 and 63.9%**. The DevOps fixture produced **30/100 and 4.7%**, with zero mandatory coverage and zero project relevance. The ATS figures are local checklist estimates. Employer screening results and selection probabilities were not measured.

## Architecture and scope

Prepare accepts pasted text or the existing supported uploads. The backend parses clauses into required, preferred, responsibilities, eligibility, deadlines and unresolved wording. The student reviews these fields before creating a company-specific analysis. Each saved analysis records the reviewed target and résumé snapshot, with an owner and revision. The evidence engine classifies source excerpts, and the matching engine produces independent keyword, format, project and readiness results. The same reviewed target feeds the PDF review and newly generated roadmap.

The optional AI requirements endpoint receives selected unresolved JD clauses only. Core parsing, eligibility, scoring, coaching and all reported numerical results run offline. Verified practice counts use first-seen correct technical answers on on-time submissions for the signed-in student's matching topics. They are reported separately from document evidence.

## Baseline captured before production changes

Local checks used the fictional vacancies and anonymous résumé in `backend/test_phase4.py`. The configured private résumé and workspace PDF fixture were unavailable. The technical slots in the Java, ML and DevOps notices produced ATS estimates of 58, 52 and 30, and readiness of 47.4, 63.9 and 4.7 respectively. Java's degree requirement was absorbed by the responsibilities section. Review of the 3.1 rubric confirmed that these are two independent calculations.

| Severity | Baseline reproduction | Root cause in original checkout |
|---|---|---|
| High | Good-to-have Git was required. Willingness to learn AWS was required. Work authorization became the Authorization technical skill. | Incomplete heading, eligibility and modality patterns in `backend/requirements_parser.py:7` and default required section in `:100`. |
| High | Python with either Flask or FastAPI became one three-way choice. | `listed_terms` at `backend/requirements_parser.py:62` flattened all technologies in an OR clause. |
| Medium | Degree qualification after responsibilities stayed in responsibilities. Backlogs became a preferred skill. | Eligibility detection ran after the responsibilities short circuit, with few recognized conditions. Analysis rendered strings and had no eligibility evaluator. |
| Medium | Whitespace-only input passed minimum length. Edited mandatory/preferred duplicates could persist. | `backend/main.py:163` and `:290` accepted untrimmed input and normalized each group independently. |
| Medium | No in-place requirement revision or explicit way to recompute a historical target with current profile evidence. | `backend/main.py:321` only accepted decision, detail, approval and reference changes. |

| Medium | ML evaluation had source evidence despite the literal keyword being absent. The keyword badge still showed a hit. | The Analysis keyword list rendered the broader evidence-presence flag from the API. It now renders the keyword flag and identifies semantic-only support. |
| Medium | An empty technical target displayed a format-only value under a target-specific ATS label. | The legacy checklist score fell back to format when keyword coverage was unavailable. The API now exposes a nullable target estimate, and the analysis and dashboard display its availability explicitly. |
| Medium | Returning from requirement review to a populated JD changed the text area's accessible name. | The Job description label in Prepare wrapped the textarea. An explicit accessible name now remains stable when the field is remounted. |
| Medium | A long uninterrupted token made unnecessary catalogue scans. | Oversize individual clauses now remain available for review before technical term scanning. Whole-input validation allows at most 100,000 characters. |

## Matching and score verification

| Fictional target | Mandatory literal hits | Preferred literal hits | Format | Weighted keywords | ATS before → after | Readiness before → after |
|---|---:|---:|---:|---:|---:|---:|
| Associate Java Backend Developer | 8/9 | 0/6 | 50 | 67 | 58 → 58 | 47.4 → 47.4 |
| AI/ML Engineer | 5/7 | 0/7 | 50 | 54 | 52 → 52 | 63.9 → 63.9 |
| DevOps | 0/6 | 2/5 | 50 | 10 | 30 → 30 | 4.7 → 4.7 |

For each available group, divide literal hits by reviewed slots. Combine unrounded group percentages using weights 3 and 1. Omit absent groups and round to a whole percentage. Format is the rounded percentage of available format-check weight passed. Average format and rounded keyword coverage equally, then round once more. All these integer rounds use nearest with ties to even. Java therefore yields round((50 + 67)/2) = 58. ML yields 52 and DevOps yields 30. Checks carry their own group-relative deductions. An absent target estimate displays as unavailable. The legacy score field remains available for the format-only checklist. The fixture tests independently rebuild the integer estimates and the Phase 3.1 readiness calculation.

Java's nine slots include separate Data Structures and Algorithms. Spring Boot, REST APIs and PostgreSQL have implementation excerpts. Java is associated with the portfolio stack. OOP, Data Structures and Algorithms are academic; Git is listed. SQL has a database clue and requires verification. All six preferred technologies lack direct evidence. The six responsibility bullets stay available as duties; they contribute no additional mandatory slots.

All six ML concepts other than scikit-learn have demonstrated evidence; five of the seven required slots have an affirmative literal hit. Evaluation metrics support Model Evaluation. TensorFlow, PyTorch, Deep Learning and AWS receive no automatic implementation evidence. For DevOps, Python and Git contribute only to the preferred group. Earlier Phase 3.1 tests also reran for API Design, Database Design, Query Optimization, Data Visualization, algorithm context and duplicate project claims.

## Natural language, alternatives and failure cases

| Prose fixture | Previously extracted issue | Expected and observed after correction | ATS before → after |
|---|---|---|---:|
| Integration trainee | Git mandatory | Java or Python in one mandatory slot; Git preferred; minimum CGPA separate | 75 → 75 |
| Web trainee | Prior-experience waiver discarded | React mandatory, Docker preferred, experience explicitly waived | 62 → 62 |
| Platform trainee | Python counted as an alternative to a framework; backlogs became a skill | Python mandatory plus one Flask/FastAPI slot; PostgreSQL preferred; backlogs separate | 69 → 75 |
| Analytics minimum qualifications | Tableau and willingness-to-learn AWS mandatory; location discarded | SQL mandatory, Tableau preferred, willingness reviewed, location separate | 25 → 25 |
| QA trainee | Work authorization counted as technical Authorization | NimbusWidget retained as a custom mandatory slot; Docker waived; Git preferred; authorization separate | 38 → 38 |

Separate regression cases cover Java/Python, React/Angular/Vue, PostgreSQL/MySQL, the three cloud providers, Docker AND Kubernetes, grouped alternatives, reordered aliases and duplicates across priority groups. Nested alternatives and ambiguous comma/OR tails retain their original text for review. Introductory narrative and aspirational statements can be reviewed without score credit. Unknown short technology names survive as provisional requirements. The detailed JD inputs follow below.

The API returned 422 for empty, whitespace-only and 100,001-character notices. Short, Unicode-only and punctuation-only notices with no assessable terms yielded unavailable technical results. Tests exercised a 100,000-character token, a thousand repeated lines, malformed bullet markers and duplicate aliases. The browser disabled comparison and showed a correction message for an empty requirement set. Repeating Python 100 times left skill strength and readiness unchanged. The false-match tests covered all eight traps in the brief, including financial transactions, React/TypeScript, PostgreSQL/SQL and negated skills.

## Eligibility and recommendations

| Reviewed condition | Result on the undergraduate fixture |
|---|---|
| Minimum CGPA 7.0 or 8.0, tested separately | Meets each threshold with an explicit 8.35/10 |
| Minimum CGPA 9.0 | Does not meet |
| Minimum 75% academic percentage | Information unavailable; no conversion from CGPA |
| Bachelor's degree in Computer Science | Requires verification of completion |
| Specific graduation year | Information unavailable |
| Fresher; 0–1 years | Meets on the explicit statement of no professional experience |
| Minimum two years of professional experience | Does not meet on that same evidence |
| No active backlogs; location; work authorization | Information unavailable for each condition |

An empty employment section alone cannot establish zero years. The evaluator uses reviewed education and professional-experience fields for threshold decisions. Separate conditions retain their source wording. Alternative or uncertain eligibility rules require human review. No academic project becomes employment. Eligibility has zero score weight. Coaching distinguishes missing mandatory skills, indirect SQL clues, academic knowledge, listed skills, project associations, optional gaps, documented outcomes and conditions to verify. Recommendations request observed measurements only.

## Target management and browser results

Target revisions normalize aliases and groups, reject stale revision writes with HTTP 409, and recalculate against the saved snapshot. The original JD remains available. Target-local evidence corrections are retained for requirements that survive an edit. Saving revised requirements clears prior export approvals. Editing the master résumé flags an older comparison. The student can explicitly replace its snapshot with the current reviewed profile; this clears target-local résumé edits, decisions and approvals. Other targets keep their snapshots. Per-revision review caching and the updated review-format version prevent reuse of prior generated reviews. Historical study plans remain saved; generating a new plan uses the current analysis.

Playwright ran the original smoke journey and the Phase 4 extension against a compiled client on a disposable loopback server. It signed out and signed in, uploaded the synthetic résumé as UTF-8 text, saved the review, exercised invalid-JD feedback, extracted the Java vacancy and inspected eligibility, evidence, coaching, readiness and ATS. It revised this target to Kubernetes alone, observed the ATS change from 58 to 25, refreshed the browser, switched to the other company target, updated that target's historical résumé and returned to verify the first target still scored 25. API regressions additionally covered moving Git from mandatory to preferred, removing SQL, adding a custom technology, re-login and unchanged master content.

The browser completed transitions to the populated views, including after recalculation and refresh. Desktop 1280 px and mobile 390 px overflow checks passed. The final run recorded **53 HTTP 200 API responses and one expected 401** from the signed-out workspace probe, one corresponding console error, zero transport failures and zero unhandled page exceptions. The controls exercised in these journeys completed their actions. Browser summary timings were 21 ms median for two uploads, 14 ms for six role-ranking requests, 53 ms for two analysis requests and 5 ms for eight workspace requests.

## Local performance

Twelve sequential measurements per operation used the Java fixture. HTTP measurements include the in-process FastAPI test client, student lookup and serialization. The recommendation measurement includes generating the underlying insights.

| Operation | Median ms | Maximum ms |
|---|---:|---:|
| JD extraction | 0.503 | 0.633 |
| Reviewed requirement normalization | 0.054 | 0.224 |
| Standalone ATS check | 10.591 | 16.644 |
| Target evidence rows | 2.130 | 2.725 |
| Insights with recommendations | 3.664 | 4.603 |
| Repeated saved-analysis insights HTTP request | 8.621 | 13.016 |

The standalone and composed measurements run under different request-local scan-cache scopes. These samples describe local fixture latency only.

## Verification, privacy and limits

| Executed check | Result |
|---|---|
| Backend acceptance V1, V2 and V3 | All passed on disposable SQLite databases |
| Full pytest run with cache provider disabled | 113 passed, zero failed, 2 optional private-PDF skips |
| Synthetic evaluation | 18 profiles, 24 true positives, zero false positives or missed labels; all four structure and four requirement cases passed |
| TypeScript/Vite production build | Passed |
| Python dependency consistency | No broken requirements |
| Chrome production-client smoke plus Phase 4 journey | Passed |
| Optional provider | Offline path and mocked provider failure/unsupported suggestions passed; existing source-grounding and timeout regressions passed |

Initial verification exposed a local pytest temporary-directory permission error. The API test fixture now uses a fresh shared in-memory SQLite database per test. An early browser run used the wrong starting step for a returning student. Correcting that navigation exposed the JD accessible-name issue on returning from review. The corrected flows passed the final run.

The allowed local fixture locations contained no private PDF. All reported résumé results are synthetic. The tests did not sign in to, upload to or edit a real student account. Core analysis sends no data to a paid provider. Optional clause interpretation uses bounded inputs, redacts supported contact patterns, requires structured output and checks suggestions against the submitted clause before a student can accept them. A live provider was not contacted. Treat evidence and eligibility as student-reviewed claims. Text parsing cannot establish document authenticity, legal eligibility or employer-specific screening policy.

Known limits include unfamiliar prose, scope across poorly delimited headings, incomplete dates, unnamed academic scales, ambiguous degree equivalence, relocation and sponsorship conditions. Individual clauses longer than 2,000 characters are preserved for review. Saved analysis deletion is not supported by this interface; disposable test databases provided cleanup. Browser testing covered local Chrome on Windows. External providers, other browser engines, PostgreSQL under load and employer ATS systems were outside this run.

## Implementation files

| Area | Files |
|---|---|
| Parsing, eligibility, score explanations | `backend/requirements_parser.py`, `backend/eligibility.py`, `backend/match.py` |
| Target persistence, ownership, revision and derived results | `backend/main.py`, `backend/deps.py`, `backend/routes/insights.py`, `backend/routes/review.py`, `backend/routes/dashboard.py` |
| Prepare, Analysis and dashboard views | `src/pages/Prepare.tsx`, `src/pages/Analysis.tsx`, `src/pages/Dashboard.tsx`, `src/api.ts`, `src/main.tsx` |
| QA and documentation | `backend/test_phase4.py`, `backend/browser_smoke.py`, `docs/SCORING_METHODOLOGY.md`, this report |

## Manual verification checklist

1. In a test account, upload the anonymous fixture and confirm its three projects and reviewed skill list.
2. Paste the Java vacancy. Check nine mandatory slots, six preferred slots, six duties and two eligibility conditions.
3. Open Analysis. Verify ATS 58, readiness 47.4%, and the quoted Spring Boot, REST and PostgreSQL evidence. Check the SQL verification prompt.
4. Use the ML and DevOps notices in separate targets. Compare the literal hit counts with the semantic evidence in the table.
5. Edit requirements on one target, save, reload and reopen it. Switch companies and verify the other analysis and the master résumé.
6. Edit the master profile. Inspect the historical-snapshot notice, then refresh only the intended target.
7. On mobile, expand evidence and eligibility. Check long text, navigation and absence of horizontal overflow.

## Full fictional vacancy inputs

### Java backend

> Company: Test Technologies Pvt. Ltd.
> Role: Associate Java Backend Developer
> Experience: Fresher / 0–1 years.
> Required:
> - Java
> - Spring Boot
> - REST APIs
> - SQL
> - PostgreSQL
> - Object-Oriented Programming
> - Data Structures and Algorithms
> - Git
> Preferred:
> - Docker
> - JUnit
> - Hibernate
> - Maven
> - Microservices
> - AWS
> Responsibilities:
> - Develop backend services using Java and Spring Boot.
> - Design RESTful APIs.
> - Design relational database schemas.
> - Optimize database queries.
> - Implement user authentication.
> - Write unit tests and participate in code reviews.
> Qualification:
> Bachelor's degree in Computer Science or related discipline.

### AI/ML engineering

> Required: Python, Machine Learning, Data Preprocessing, Feature Engineering, Model Training, Model Evaluation and scikit-learn.
> Preferred: TensorFlow, PyTorch, Pandas, NumPy, Docker, MLflow and AWS.

### DevOps

> Required: Linux, Docker, Kubernetes, CI/CD, Terraform and AWS.
> Preferred: Jenkins, Prometheus, Grafana, Python and Git.

### Integration trainee

> Role: Integration trainee
> Must have Java or Python. Good to have Git. Minimum CGPA of 7.0.

### Web trainee

> Role: Web trainee
> Essential: React. Familiarity with Docker is preferred. No prior experience necessary.

### Platform trainee

> Role: Platform trainee
> Mandatory: Python with either Flask or FastAPI. Nice to have PostgreSQL. No active backlogs.

### Analytics qualifications

> Minimum qualifications: SQL. Exposure to Tableau is an added advantage. Willingness to learn AWS. Location: Pune.

### QA trainee

> Role: QA trainee
> Required: NimbusWidget. Docker is not required. Desirable: Git. Work authorization required.

## Phase 4.1 — Real-résumé QA follow-up

The manual Java backend case supplied with the brief reported 78% ATS, 88.9% required and 0% preferred keyword coverage, 66.7% overall keyword coverage, 88% format and 47.8% evidence-based readiness. Those figures are the user’s baseline. All reruns below used fictional notices, synthetic profiles and disposable test databases. The private PDF was unavailable for replay.

| Finding and root cause | Verified behavior after correction |
| --- | --- |
| Eligibility looked for a candidate experience statement. The singular fresher pattern also missed the plural permission. | “Freshers are eligible” meets the employer’s experience condition even with an empty employment section. A positive minimum still requires a candidate fact. Conditional waivers receive review. A combined permission, degree and CGPA fixture produces three independent results. |
| SQL appeared in the mandatory verification bucket, while review text, draft learning gaps and some role lists inferred absence from the direct evidence flag. | Rows now carry the primary coaching state alongside direct evidence and keyword presence. PostgreSQL or query evidence can prompt SQL verification with zero direct SQL credit. Literal ATS coverage still reports the absent term. |
| The review treated all project lines as bullets and added the same example result to each line without a metric. | Project blocks retain titles, stack lines, order and original excerpts. A relevant descriptive line can prompt for API scale or latency, database schema or query measurements, dashboard scope, or measured model performance. Prompts are optional, separate from the editable draft and limited to one per measurement category per project. |
| Individual skill advice had two generic branches. The keyword checklist also produced a duplicate high-severity preferred warning. | A mandatory gap has high priority and an optional gap has low priority. Academic, listed, project-associated and indirect evidence each receive different guidance. The ATS checklist continues to show literal coverage. Cached reviews regenerate on first access. |
| The simulator applied assumptions to already demonstrated rows, including hypothetical keyword presence, and charged study time on every selection. | Demonstrated requirements earn zero additional readiness or study hours. A skill can satisfy a matching alternative in a comparison target. Projection uses the existing readiness formula and holds observed project evidence fixed. |
| Older saved drafts could contain a generated bracketed instruction. | The suggested and tailored PDF endpoints reject recognized unfinished coaching markers and request a correction. No placeholder or measurement question is inserted into new résumé content. |

### Verification

The Phase 4 synthetic Java fixture still scores **58% ATS and 47.4% readiness**, with eight of nine required keywords and zero of six preferred keywords. The ML and DevOps scoring fixtures also retain their earlier expected results. No score weights were changed.

The simulator API regression creates an approved fact and a correctly answered, submitted technical practice attempt. It checks required-only, preferred-only, combined, repeated, already demonstrated and alternate-role scenarios. The test compares the saved analysis, actual insights, master workspace, submitted result and extracted tailored PDF text before and after simulation.

| Check | Result |
| --- | --- |
| Backend acceptance suites 1, 2 and 3 | All passed |
| Full pytest run | 125 passed, 2 skipped because the optional private PDFs were unavailable |
| Offline evaluator | 24 true positives, zero false positives or negatives across 18 profiles. All four structure and all four requirements fixtures passed. |
| Production frontend build and pip dependency check | Both passed |
| Compiled Chrome smoke journey | Passed, including the fresher permission and SQL review in the UI, simulation, career comparison and mobile navigation. Zero page exceptions and zero transport failures. One expected unauthenticated workspace request returned 401. |

Implementation files were `backend/eligibility.py`, `backend/requirements_parser.py`, `backend/match.py`, `backend/evidence.py`, `backend/review.py`, `backend/routes/insights.py`, `backend/routes/review.py`, `backend/main.py`, `src/api.ts` and `src/pages/Analysis.tsx`. Verification and documentation changes are in `backend/test_phase4.py`, `backend/browser_smoke.py`, `README.md` and this report.

The permission and project classifiers use deterministic text patterns. Unusual conditional clauses and ambiguous project formatting still benefit from human review. Optional measurement prompts depend on recognizable text in the descriptive line. The export check covers the application's known legacy markers. Live paid AI behavior and private-PDF extraction were outside the synthetic rerun.

## Final Phase 4.1 debugging — the server on port 8010

**Confirmed cause.** The previous report verified a newly started process on port 8011. Port 8010 still had the older Python process (PID 21240). Both served the same compiled JavaScript bundle from disk. The signed-in Chrome tab on 8010 displayed “SQL is missing from your résumé” and “Java needs stronger evidence”. Opening the same historical target’s authenticated review endpoint returned those strings and review format 7. A read-only inspection found two persisted version 7 reviews. Regenerating against an old server runs its old builder again.

**Request path.** In `src/pages/Analysis.tsx`, Review calls `loadReview` and renders the titles, details and severity from the response. The Improved résumé tab reads the same response’s `rewritten` field. Both regenerate buttons POST to `/api/analyses/{id}/review`. In `backend/routes/review.py`, GET checks the owner, analysis revision and review format before using a cached payload. POST calls `_build` directly. Both build paths call `match.insights` and `review.build_review`, then save the combined review under the current analysis revision. The React client replaces the entire review with the returned payload.

**Corrections.** Both local servers were restarted with backend reload enabled. The new health response exposes `review_format: 9` for checking the running process. Format 9 invalidates version 7 and 8 payloads on access. `backend/match.py` now supplies skill-specific coaching alongside the primary evidence state. The review, Evidence tab, biggest gaps and newly generated roadmap steps reuse it. Job gap lists also use the primary state. `src/api.ts` and the draft preview now include coursework and certifications, which the previous preview omitted even when the API and PDF contained them. Other affected functions are `backend/review.py:build_review`, `backend/roadmap.py:generate` and `backend/main.py:health`.

| Requirement | Historical version 7 | Version 9 API and rendered Review |
| --- | --- | --- |
| SQL | SQL is missing from your résumé · high | Verify SQL · high. Related database evidence prompts a practical query-writing exercise. |
| Java | Java needs stronger evidence · high | Java is project-associated · high. Describe the part personally implemented. |
| OOP | OOP needs stronger evidence · high | OOP has academic evidence · high. Implement a small exercise. |
| Data Structures, Algorithms | Each needs stronger evidence · high | Each has academic evidence · high. Complete a timed coding exercise and explain the implementation and complexity. |
| Git | Git needs stronger evidence · high | Git is listed · high. Verify branching, committing and resolving a merge conflict. |
| Docker, AWS | Each is missing from your résumé · medium | Each has no supporting evidence · low. |

**Historical data.** Both actual saved analysis revisions were copied read-only into a disposable local database and exercised through the authenticated GET endpoint with AI disabled. Each upgraded to format 9, returned the eight outcomes above and retained exactly one coursework line and four certification lines. Each scored 78% ATS and 47.8% readiness. Tests made no changes to the original snapshots, master profile or approvals.

**Browser and API regressions.** `backend/fixtures/review_v7.json` was generated with the older review builder using a synthetic résumé. `backend/test_phase4.py` exercises historical and fresh targets, cache hits, regeneration, both PDF exports and preservation of saved analysis data. `backend/browser_smoke.py` checks visible coaching and severity for all eight entries, reloads a saved target with the version 7 cache installed, and exercises Regenerate draft after reseeding the old cache. The captured POST returned format 9; the UI showed the coursework and certification sections and the refreshed coaching. Chrome recorded 61 successful API responses, one expected unauthenticated request, zero transport failures and zero page exceptions.

**Final checks.** All three backend acceptance suites passed. Pytest reported **127 passed, 2 skipped** (optional private-PDF fixtures unavailable). The evaluation suite reported 24 true positives, zero false positives and zero false negatives, with all eight structure and requirements fixtures correct. The production frontend build and dependency check passed. Both local health endpoints reported format 9.

**Verification boundary.** The original signed-in browser and its historical API were observed directly before restart. After restart, browser control paused when it detected user input. The updated UI observations above came from the compiled Chrome regression on a disposable database. The actual saved targets were verified through the isolated API replay. A live tab already displaying the previous response needs a reload or regeneration to fetch the updated payload.

## Phase 5 — Roadmap & Learning Recommendations

*Source: `development/PHASE_5_QA_REPORT.md`*

## Outcome

Analysis → **Skill gaps** generates a preparation plan for the selected saved vacancy or role template. Students can compare what fits their available hours, see why each requirement needs attention, inspect compatible project work, track progress and compare career paths. The planner runs offline. On the synthetic Java target, five hours gives two useful choices: clarify Java and verify Git (five hours, projected 53.8%), or verify SQL (four hours, projected 55.0%). Current readiness is 47.4% in both cases.

## Starting point and architecture audit

Development started on a clean working tree at local commit `e03cc5b`. The Phase 3 and 4 reports, scoring methodology, README and implementation were reviewed. The original roadmap reproduced a 159-hour, 12-step plan for the Java fixture at five hours per week. It divided all steps into weeks and estimated hours from learning resources. It had no hard budget, no selection among feasible subsets and no comparison of the value of those subsets. The existing simulator could evaluate named assumptions but repeated a complete insight calculation. The roadmap remains available for longer-term study.

| Existing component | Phase 5 use |
| --- | --- |
| Student profile, reviewed analysis and revision | Load the owned saved snapshot. Historical targets retain the résumé they were created with. |
| Evidence engine, skill catalogue and match rows | Reuse canonical identity, provisional identity, matched alternatives, evidence level, source lines, project boundaries and Phase 4.1 coaching. |
| Role packs, project evidence and readiness breakdown | Compare the existing 37 packs and reuse the existing calibrated score and observed project credit. |
| Review and dashboard | Existing review format 9 and dashboard routes continue to work. The planner opens from the selected Analysis view. |
| Submitted practice attempts | Count first-seen, correct, on-time technical and coding answers by exact canonical topic using the existing aggregation. |
| Optional AI provider | No Phase 5 request invokes a model. Untrusted résumé and notice text is treated as data. No inference service, key or network call is needed. |
| Caching | Request-local tokenization and an evidence index are shared across candidates and career comparisons. Recommendations and projections are recomputed. No cross-request recommendation cache or AI output is persisted. |

## Classification and evidence

Each row includes a canonical or provisional ID, required/preferred status, alternatives, chosen option, primary state, excerpt when available, reason, action, exercise, prerequisites, estimated hours and hypothetical improvement. Unsupported requirements have an empty excerpt. Verified topic performance is a separate assessment record on the row.

| Document state | Preparation action | Default effort range |
| --- | --- | --- |
| Demonstrated | Retain the evidence. Exclude from learning bundles. | 0 h |
| Project-associated | Identify the part personally implemented and demonstrate it. | 1–2 h |
| Listed | Verify the claim through a practical exercise. | 2–4 h |
| Indirect | Check the relationship and verify the specific skill. | 2–5 h |
| Academic | Turn coursework into a runnable implementation or coding assessment. | 3–7 h |
| Unsupported mandatory | Build a bounded implementation in a compatible project or try a standalone exercise. | 5–11 h with a project, otherwise 6–14 h |
| Unsupported preferred | Offer an optional enhancement. | Same effort rules as mandatory |
| Correct topic assessment | Show the question-based result separately from practical implementation. | No résumé credit |

Confidence selects the low end, rounded midpoint or high end. An explicit per-requirement hour estimate takes precedence. A non-target foundation exercise defaults to three hours. Each future project exercise also carries an estimate, which can differ from the time to clarify an existing claim. These estimates cover one deliverable, not mastery. Unsupported custom requirements remain eligible for a standalone exercise.

## Dependencies, priorities and selection

The versioned dependency catalogue uses canonical skill IDs. Strict dependencies are planning prerequisites for learning unsupported skills. Recommended groups provide educational context, and helpful relationships identify compatible projects. A group can accept alternatives. Validation rejects unknown IDs, self-edges, repeated edges and cycles across strict alternatives. Dependencies never change employer requirements. Evidence clarification and verification can use existing work without first completing a new learning chain.

The planner chooses one concrete option per requirement, preferring documented evidence, then stronger evidence level, fewer unmet strict prerequisite groups and lexical order. For strict foundations it prefers supported options and options already being planned. Shared foundation exercises are charged once. Ready tasks are ordered by priority within each topological layer.

The displayed priority is the sum of these factors. Each task shows its own contributions.

- 100 for a mandatory requirement and 20 for an immediate prerequisite of mandatory work.
- Ten times the marginal readiness gain divided by task hours.
- Four for a listed or indirect claim that can be verified, three for compatible project work and two when the task alone fits the budget.

Priority orders recommendations. Bundle selection evaluates complete feasible schedules under separate strategy objectives. Available hours are the whole hours in the smaller of the study-day allowance and the inclusive deadline window, using the browser's local UTC offset. A same-day deadline can use today's allowance. Zero hours produces an empty plan. Past deadlines and out-of-range estimates are rejected.

| Strategy | Objective, in order |
| --- | --- |
| Mandatory first | Maximize mandatory slots addressed, then projected gain. |
| Maximum gain | Maximize combined projected gain, then mandatory slots addressed. |
| Project focused | Maximize tasks connected to existing projects, then mandatory coverage and gain. |
| Balanced | Gain + twice mandatory coverage + project count, with an extra count for the preferred practice/project mode, then mandatory coverage. |

Ties prefer fewer hours and use deterministic task names. Identical winning bundles share a single strategy option. Optional targets can be excluded; a prerequisite of mandatory work may still be scheduled. Selected, remaining mandatory, optional and deferred work are all reported.

For up to eight eligible target candidates the search enumerates feasible subsets with prerequisite closure. It is exact for the selected alternatives, effort assumptions and strategy objective. Beyond eight, the union of the best ten partial bundles per strategy is retained at each step. This bounded search can miss a better combination. The limits are named parameters in `preparation.bundles`; the API supports up to 200 target slots. The independent five-slot reference found a best projected readiness of 45.6%. Exact search and an intentionally narrow two-wide beam both reached 45.6% in this case.

Each feasible set is evaluated by the same `match.project_readiness` used by the existing simulator endpoint. It overlays hypothetical evidence on the reviewed rows, preserves demonstrated credit, and calls the readiness component calculation shared with actual analysis. Phase 5 assumes a future reviewed implementation; it awards no credit for entering a preference or checking a progress box. Observed project relevance stays fixed. There is no summation of individually rounded gains.

For n candidates, v task nodes and e strict links in a bundle, exact search visits at most 2^n subsets; the beam considers up to roughly 4 × width partial states per iteration. Each scored candidate includes prerequisite scheduling, priority-ordered topological layers and a linear pass over target rows. Sorting candidates for pruning adds ranking overhead. The role comparison shares evidence scans across the union of mandatory slots. These trade-offs keep common targets interactive without a trained model or a persistent score cache.

## Project work, career transitions and progress

Project matching scans reviewed project blocks for the chosen skill and curated compatible technologies. Direct overlap and a concrete activity increase preference. The interface quotes the matched line, names the anchors, and gives a future exercise, expected artifact, verification method, hours and hypothetical gain. A Java implementation can support adding JUnit; an unrelated project falls back to a standalone exercise. Project recommendations never enter the résumé or exported PDF.

Career comparison uses two catalogue roles and the same historical résumé. A shared slot has at least one technology option in common with the source role. The comparison shows reusable evidence, new mandatory and preferred slots, alternative groups, estimated additional and total remaining mandatory exercise hours, destination readiness and a projection for the selected bundle. A shortlist orders other roles by remaining mandatory exercise hours. This estimate excludes prerequisite time and job-market conditions. The planner gives one concrete alternative per slot; it does not globally search every possible technology substitution.

Self-report statuses are Not started, In progress, Completed (self-reported) and Awaiting verification. Only supported scored practice produces a verified topic-check result. Practical implementation still needs reviewed evidence. The existing question bank does not execute or grade submitted projects. Historical progress is scoped to the owning student, analysis and revision. Editing or refreshing a target starts a new revision's plan.

## API, compatibility and files

| Operation | Contract |
| --- | --- |
| GET `/api/analyses/{id}/preparation` | Returns current revision, saved preferences or null, and task progress. |
| POST to the same resource | Accepts revision, days, hours, daily/weekly period, optional deadline and UTC offset, confidence, mode, optional-skill inclusion, effort overrides and an optional pair of catalogue roles. Saves preferences and returns tasks, summary, budgets, bundles and comparison. |
| PATCH to the same resource | Accepts revision, reviewed actionable skill and self-report status. Returns the stored status. |
| GET `/api/health` | Adds `preparation_version: 1`. Review format remains 9. |

Ownership failures return 404, stale revisions return 409, invalid preferences return 422. The existing simulator URL and response shape remain available. The migration adds two preparation tables. No student, snapshot or review schema is replaced. The client discards displayed projections on preference changes and remounts on target/revision changes.

Implementation files: `backend/preparation.py`, `backend/data/preparation_dependencies.json`, `backend/migrations/010_preparation_tasks.sql`, `backend/match.py`, `backend/routes/insights.py`, `backend/main.py`, `src/pages/PreparationPlan.tsx`, `src/pages/Analysis.tsx` and `src/style.css`. Verification and documentation: `backend/test_phase5.py`, `backend/browser_smoke.py`, `README.md`, `docs/SCORING_METHODOLOGY.md` and this report.

## Verification results

| Scenario | Observed result |
| --- | --- |
| A, Java | SQL verification, Java implementation clarification, academic OOP/DSA, listed Git, optional preferred technologies and a JUnit opportunity in the portfolio project. |
| B, ML | ML Engineer, Applied AI Engineer and MLOps Engineer comparisons reused reviewed model evidence and quoted project lines. |
| C–E, unrelated, complete and alternative targets | Unrelated work yielded standalone exercises. A fully demonstrated target had no learning tasks or gain. Java/Python, React/Angular and PostgreSQL/MySQL each occupied one slot. |
| F, time budgets | 0, 5, 20, 40 and 100 hours respected the cap. The Java maximum-gain projections were respectively 47.4%, 55.0%, 67.8%, 81.6% and 86.8%. |
| G–H, graph and optimization | Cycle, unknown and duplicate-reference checks passed. React preceded Next.js; Java was charged once for shared foundations. Exact results matched exhaustive comparison. Combined and mention-level projections matched independent full insight recalculation. |
| I–J, privacy and historical targets | Two users and two targets remained isolated. A version 7 review fixture did not affect planning. Changing the master profile did not change the historical plan until explicit refresh. Approved PDF text, actual insights, snapshot and submitted practice result matched before and after planning. |
| K–L, input and future work | Empty targets, unknown skills, negation, aspiration, keyword repetition, embedded instructions, invalid time and timezone boundaries were exercised. Future project ideas remained outside the stored profile. |

All three acceptance suites passed. Pytest reported **145 passed and 2 skipped**, including 18 new Phase 5 cases. The two optional private-PDF fixtures were unavailable. The offline evaluator reported 24 true positives, zero false positives or negatives, and four out of four each for structure and requirement fixtures. TypeScript and the Vite production build passed. Pip reported no broken requirements.

The compiled Chrome journey used a disposable SQLite database on port **52800**, process **26028**, with asset **index-DD1xu3uS.js**. It exercised login, upload, review, target selection, Skill gaps, time preference validation, strategy calculation, project evidence, career comparison, progress, practice navigation, zero-hour recalculation and desktop/mobile overflow checks. It recorded 69 successful API responses, the expected initial unauthenticated workspace request, zero transport failures and zero page exceptions.

Port **8010** initially still advertised only review format 9 despite a pending Windows Uvicorn reload. With no established connections, the idle worker was recycled under its existing listener. The replacement worker **2412** exposed preparation version 1 and all three preparation methods in OpenAPI. The port served the same JavaScript asset bytes as the tested build. The previous 8011 server also reports preparation version 1. Read-only verification found unchanged master profile and saved analysis digests, one existing session before and after, and zero preparation rows in either new live table. All automated writes used disposable databases.

## Performance measurements

Seven calls per operation on Windows, CPython 3.14.3, Intel Core i5-1334U. Columns show median / maximum milliseconds. API values include authenticated FastAPI TestClient dispatch, planning, career comparison and SQLite preference persistence. Component measurements use an already reviewed snapshot. These are local functional benchmarks.

| Operation | 5 slots, 4 candidates, exact | 30 slots, 26 candidates, beam |
| --- | ---: | ---: |
| Gap classification | 0.255 / 0.300 | 1.645 / 2.004 |
| Priority ranking | 0.009 / 0.016 | 0.052 / 0.084 |
| Dependency ordering | 0.006 / 0.015 | 0.008 / 0.026 |
| Individual projection | 0.012 / 0.019 | 0.023 / 0.033 |
| Bundle optimization | 0.369 / 0.403 | 6.610 / 7.500 |
| One project recommendation | 0.020 / 0.034 | 0.019 / 0.048 |
| Career comparison | 7.277 / 7.686 | 6.985 / 7.782 |
| End-to-end API | 12.226 / 18.947 | 22.636 / 23.972 |

## Limits and manual verification

Estimates and compatibility relationships are curated planning assumptions. A short exercise provides evidence to review, without guaranteeing proficiency or employment. A large-target strategy is approximate. Custom requirements can have limited project matches, prerequisites or assessment-bank coverage. Long-term curriculum generation remains a separate roadmap function. Browser verification used synthetic accounts and Chrome; no authenticated automation was run against the student's live workspace.

1. Open a saved analysis on port 8010 and select **Skill gaps**.
2. Enter seven days and five hours per week, then calculate. Inspect a priority explanation and its quoted evidence.
3. Compare strategies and a destination role. Inspect a future project deliverable and the time charged for its foundations.
4. Change the budget to zero and recalculate. The selected schedule should be empty and the projection should equal current readiness.
5. Change a task's progress, reopen the target and verify that the saved status returns. Open Practice or Roadmap for follow-up.


## Sprint Stage 1 · Passed

With 13 hours and an unsupported Next.js or React requirement, equal direct-prerequisite counts previously selected Next.js and missed a feasible bundle. Option selection now counts distinct transitive foundations in the curated acyclic graph. React fits in 13 hours. Other technology choices remain locally selected before bundle search. Full boundary run: 146 pytest passed, two optional private-PDF skips; acceptance 1–3, evaluation, build and pip check passed. Chrome passed on disposable port 58779 (PID 17636), no transport or page errors. Live 8010 advertised review 9, preparation 1, the preparation resource and index-DD1xu3uS.js. No live account writes. Next checkpoint: adaptive roadmap.

## OpenCode verification (2026-12-13)

Re-ran the current tree without changing the optimizer. Phase 5 tests passed (zero-hour, 5/20/40/100-hour budgets, shared and strict prerequisites, alternative skills, exact and beam search, career comparison, progress isolation, historical targets and PDF/readiness preservation). Full suite at this checkpoint: 163 passed, two optional private-PDF skips. The Stage 1 transitive-foundation fix remains active. No new Phase 5 defect was reproduced, so no scoring weight or selection rule was changed. Phase 7 later reused the Phase 5 target selection only through existing review and readiness data.
