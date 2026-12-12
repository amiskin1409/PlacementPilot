# PlacementPilot Phase 2 and Phase 3 QA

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
