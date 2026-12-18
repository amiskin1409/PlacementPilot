"""Headless smoke test against the compiled client and an isolated SQLite workspace."""
import os
import socket
import tempfile
import threading
from datetime import date, timedelta
from time import perf_counter
from urllib.parse import urlsplit
from collections import Counter, defaultdict
from statistics import median
from pathlib import Path

import uvicorn
from playwright.sync_api import sync_playwright

from . import browser_css


def phase4_journey(page):
    from .test_phase4 import JAVA, RESUME
    page.set_viewport_size({"width": 1280, "height": 820})
    page.get_by_role("button", name="Sign out").click()
    page.get_by_label("Email", exact=True).fill("new-student@example.invalid")
    page.get_by_label("Password", exact=True).fill("Synthetic-Workspace-937")
    page.get_by_role("button", name="Sign in", exact=True).click()
    nav = page.get_by_role("navigation").first
    nav.get_by_role("button", name="Prepare").click()
    page.get_by_role("button", name="Back to résumé").click()
    page.get_by_role("button", name="Back to source").click()
    page.locator("input[type=file]").first.set_input_files({
        "name": "phase4-fixture.txt", "mimeType": "text/plain", "buffer": (RESUME + "\nCertifications\nSynthetic Engineering Certificate").encode()})
    page.get_by_role("button", name="Save résumé and choose target").click()
    title = page.get_by_label("Job title (required)", exact=True)
    notice = page.get_by_label("Job description text (required)", exact=True)
    title.fill("Phase 4 Java vacancy")
    notice.fill("We value curiosity and ownership.")
    page.get_by_role("button", name="Review job requirements").click()
    page.get_by_text("Add at least one required or preferred skill").wait_for()
    assert page.get_by_role("button", name="Compare with my résumé").is_disabled()
    page.get_by_role("button", name="Back to target").click()
    notice.fill(JAVA + "\nFreshers are eligible.")
    page.get_by_role("button", name="Review job requirements").click()
    page.get_by_role("button", name="Compare with my résumé").click()
    page.get_by_text("Eligibility conditions", exact=True).click()
    page.get_by_text("The employer permits applications without prior professional experience.", exact=False).wait_for()
    page.get_by_text("Requires verification", exact=False).first.wait_for()
    page.get_by_role("heading", name="Next best actions").wait_for()
    page.get_by_text("Evidence-based readiness · 47.4%", exact=True).wait_for()
    page.get_by_role("button", name="ATS", exact=True).click()
    page.get_by_role("heading", name="ATS-style checklist · 58%").wait_for()
    page.get_by_role("button", name="Skill gaps", exact=True).click()
    browser_css.check_preparation(page)
    page.get_by_label("Study hours", exact=True).fill("5")
    page.get_by_label("Available study days").fill("7")
    page.get_by_label("Compare from career").select_option("backend-developer")
    page.get_by_label("Compare to career").select_option("full-stack-developer")
    page.get_by_role("button", name="Calculate preparation strategy").click()
    page.get_by_text("of 5 available hours", exact=False).wait_for()
    breakdown = page.locator(".preparation-plan").get_by_role("heading", name="Mandatory requirements").locator("..")
    breakdown.get_by_text("Awaiting verification: 6", exact=True).wait_for()
    breakdown.get_by_text("Academic or listed (4)", exact=True).wait_for()
    page.get_by_role("heading", name="Career transition comparison").wait_for()
    page.locator(".preparation-plan summary").filter(has_text="SQL · Practical verification").click()
    page.get_by_label("Task progress for SQL").select_option("In progress")
    page.get_by_text("SQL · Portfolio", exact=False).first.click()
    page.get_by_text("Compatible project evidence", exact=False).first.wait_for()
    strategies = page.get_by_label("Strategy", exact=True)
    if strategies.locator("option").count() > 1:
        strategies.select_option(index=1)
    page.get_by_label("Study hours", exact=True).fill("-1")
    page.get_by_role("button", name="Calculate preparation strategy").click()
    assert not page.get_by_label("Study hours", exact=True).evaluate("(input) => input.checkValidity()")
    page.get_by_label("Study hours", exact=True).fill("5")
    page.get_by_role("button", name="Calculate preparation strategy").click()
    page.get_by_role("heading", name="Preparation strategy", exact=True).wait_for()
    page.get_by_role("button",name="Generate selected roadmap").click()
    page.get_by_role("heading",name="Learning activities").wait_for()
    page.locator("section.panel").filter(has=page.get_by_role("heading",name="Learning activities")).locator("details summary").first.click()
    page.get_by_label("Status for",exact=False).first.select_option("done")
    page.get_by_text("1 of ",exact=False).filter(has_text="completed (self-reported)").first.wait_for()
    page.reload()
    nav.get_by_role("button",name="Roadmap",exact=True).click()
    page.get_by_text("completed (self-reported)",exact=False).first.wait_for()
    page.get_by_role("button",name="Recalculate future activities").click()
    page.get_by_label("Roadmap history").wait_for()
    page.get_by_text("1 of ",exact=False).filter(has_text="completed (self-reported)").first.wait_for()
    page.get_by_role("button",name="Open practice",exact=True).click()
    page.get_by_role("heading",name="Configure your test").wait_for()
    nav.get_by_role("button",name="Analysis").click()
    page.get_by_role("button",name="Skill gaps",exact=True).click()
    calculate = page.get_by_role("button", name="Calculate preparation strategy")
    calculate.click(trial=True)
    page.route("**/preparation", browser_css.long_project_title, times=1)
    calculate.click()
    page.get_by_role("heading",name="Preparation strategy",exact=True).wait_for()
    project = page.locator(".preparation-plan summary").filter(has_text=browser_css.LONG_PROJECT)
    for theme in browser_css.themes(page):
        for width in (1280, 390):
            page.set_viewport_size({"width": width, "height": 800})
            assert project.evaluate("el => el.scrollWidth <= el.clientWidth"), (theme, width)
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        page.set_viewport_size({"width": 1280, "height": 820})
    page.get_by_label("Study hours", exact=True).fill("0")
    assert page.get_by_role("heading", name="Preparation strategy", exact=True).count() == 0
    page.get_by_role("button", name="Calculate preparation strategy").click()
    page.get_by_text("No preparation task fits this selection.").wait_for()
    page.get_by_role("button", name="Open practice", exact=True).click()
    page.get_by_role("heading", name="Configure your test").wait_for()
    nav.get_by_role("button", name="Analysis").click()
    def check_review(method, action):
        with page.expect_response(lambda response: response.url.endswith("/review") and
                                  response.request.method == method) as received:
            action()
        payload = received.value.json()
        from .routes.review import REVIEW_FORMAT_VERSION
        assert payload["format_version"][0] == REVIEW_FORMAT_VERSION
        return received.value.url.split("/")[-2]

    def check_cards():
        cards = page.locator(".review-col.minus article")
        for title, phrase in (("Verify SQL", "query-writing"), ("Java is project-associated", "personally"),
                              ("OOP has academic evidence", "implemented"), ("Git is listed", "merge conflict"),
                              ("Data Structures has academic evidence", "coding exercise"),
                              ("Algorithms has academic evidence", "coding exercise")):
            cards.filter(has_text=title).get_by_text(phrase, exact=False).wait_for()
        for skill in ("Docker", "AWS"):
            cards.filter(has_text=skill + " has no supporting evidence").get_by_text("low", exact=True).wait_for()
        assert page.locator(".change-before").filter(has_text="Portfolio Management Platform").count() == 0

    open_review = page.get_by_role("button", name="Review", exact=True).click
    aid = check_review("GET", open_review)
    check_cards()
    from .test_phase4 import seed_historical_review
    seed_historical_review(aid)
    page.reload()
    nav.get_by_role("button", name="Analysis").click()
    check_review("GET", open_review)
    check_cards()
    page.get_by_role("button", name="Improved résumé", exact=True).click()
    seed_historical_review(aid)
    check_review("POST", page.get_by_role("button", name="Regenerate draft").click)
    for section in ("Coursework", "Certifications"):
        page.locator(".draft").get_by_role("heading", name=section, exact=True).wait_for()
    page.locator(".draft").get_by_text("Synthetic Engineering Certificate", exact=True).wait_for()
    open_review()
    check_cards()
    # Phase 7: deterministic tailoring, approval and restore.
    page.get_by_role("button", name="Overview", exact=True).click()
    page.get_by_role("button", name="Continue to export →", exact=True).click()
    page.get_by_role("heading", name="Deterministic tailoring", exact=True).wait_for()
    page.get_by_text("ATS estimate before", exact=False).wait_for()
    page.get_by_text("Proposed project order", exact=False).wait_for()
    moves = page.get_by_text("Why each project moved", exact=False)
    if moves.count():
        moves.first.click()
    proposal = page.locator("article.proposal").filter(has_text="Order and normalise existing skills")
    proposal.get_by_label("Include this edit").click()
    page.get_by_text("Edit approved for this tailored version.", exact=False).wait_for()
    page.get_by_label("PDF layout").select_option("compact")
    page.get_by_role("button", name="Move up").nth(1).click()
    with page.expect_download() as download:
        page.get_by_role("button", name="Download tailored PDF").click()
    from pypdf import PdfReader
    exported = "".join(p.extract_text() for p in PdfReader(download.value.path()).pages)
    assert "Synthetic Engineering Certificate" in exported and "Coursework" in exported
    page.get_by_role("heading",name="Approved PDF comparison").wait_for()
    page.get_by_role("button", name="Restore original order", exact=True).click()
    page.get_by_text("Original project and skill order restored", exact=False).wait_for()
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    page.set_viewport_size({"width": 1280, "height": 820})
    page.get_by_role("button", name="Back to match", exact=True).click()
    page.get_by_role("button", name="Evidence", exact=True).click()
    page.get_by_text("Evidence by project", exact=True).wait_for()
    page.get_by_text("Reviewed job requirements", exact=True).click()
    page.get_by_role("button", name="Edit requirements").click()
    page.get_by_label("required", exact=True).fill("Kubernetes")
    page.get_by_label("preferred", exact=True).fill("")
    page.get_by_role("button", name="Save revised requirements").click()
    page.get_by_text("Comparison recalculated.", exact=True).wait_for()
    page.get_by_role("button", name="ATS", exact=True).click()
    page.get_by_role("heading", name="ATS-style checklist · 25%").wait_for()
    page.reload()
    nav.get_by_role("button", name="Analysis").click()
    page.get_by_role("heading", name="Phase 4 Java vacancy", exact=True).wait_for()
    page.set_viewport_size({"width": 390, "height": 844})
    page.get_by_text("Eligibility conditions", exact=True).click()
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    page.set_viewport_size({"width": 1280, "height": 820})
    nav.get_by_role("button", name="Prepare").click()
    page.get_by_role("button", name="Library developer", exact=False).click()
    page.get_by_text("Your reviewed résumé has changed", exact=True).wait_for()
    page.get_by_role("button", name="Recalculate with current résumé").click()
    page.get_by_text("Comparison recalculated.", exact=True).wait_for()
    nav.get_by_role("button", name="Prepare").click()
    page.get_by_role("button", name="Phase 4 Java vacancy", exact=False).click()
    page.get_by_role("button", name="ATS", exact=True).click()
    page.get_by_role("heading", name="ATS-style checklist · 25%").wait_for()

    nav.get_by_role("button", name="Matched jobs").click()
    page.locator(".jobs-card").first.wait_for()
    page.get_by_role("button", name="Collapse sidebar").click()
    page.get_by_role("button", name="Expand sidebar").click()
    for theme in ("Light", "Dark", "System"):
        page.get_by_role("button", name=f"{theme} theme").click()
        for width in (360, 390, 768, 1280, 1440):
            page.set_viewport_size({"width": width, "height": 860})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (theme, width)
            quick = page.locator(".topbar-actions").get_by_role("button", name="Quick test")
            target = page.locator(".topbar-actions").get_by_role("button", name="New target")
            assert abs(quick.bounding_box()["y"] - target.bounding_box()["y"]) < 2, (theme, width)
            switch = page.locator(".topbar .theme-switch").bounding_box()
            assert switch["y"] < target.bounding_box()["y"] + target.bounding_box()["height"]
            assert target.bounding_box()["y"] < switch["y"] + switch["height"]
            if width in (390, 1280):
                browser_css.capture(page, f"jobs-{theme.lower()}-{width}")
    page.set_viewport_size({"width": 1280, "height": 820})
    page.get_by_role("button", name="Add opportunity").click()
    form = page.locator("form").filter(has=page.get_by_role("button",name="Preview requirements"))
    form.get_by_label("Company",exact=True).fill("Synthetic Lab")
    form.get_by_label("Job title").fill("Synthetic Java trainee")
    form.get_by_label("Job description").fill("Required: Java, SQL. Preferred: Git. Entry level role.")
    form.get_by_role("button",name="Preview requirements").click()
    page.get_by_role("button",name="Save imported opportunity").click()
    page.locator("select").filter(has=page.get_by_role("option", name="All roles",exact=True)).select_option("")
    page.get_by_label("My imports").check()
    job = page.locator("article.job").filter(has_text="Synthetic Lab")
    job.get_by_role("button",name="Save",exact=True).click()
    job.get_by_role("button",name="Saved ✓").wait_for()
    job.get_by_role("button",name="Add to tracker").click()
    job.get_by_role("button",name="In tracker").click()
    page.get_by_label("Filter company").fill("Synthetic Lab")
    card = page.locator("article.app-card").filter(has_text="Synthetic Lab")
    browser_css.check_drag(page, card)
    card.get_by_text("Schedule and résumé").click()
    interview_date = (date.today() + timedelta(days=7)).isoformat()
    card.get_by_label("Interview date").fill(interview_date)
    card.get_by_label("Approved résumé").select_option(index=1)
    card.get_by_role("button",name="Save application details").click()
    card.get_by_role("link",name="Download associated résumé").wait_for()
    card.get_by_role("button",name="Open target preparation").click()
    page.get_by_role("heading",name="Learning activities").wait_for()
    page.route("**/api/practice/meta?*", browser_css.unavailable_section, times=1)
    nav.get_by_role("button",name="Practice library").click()
    browser_css.check_picker(page)
    page.get_by_label("Assessment type").select_option("quantitative")
    page.get_by_label("Questions",exact=True).fill("2")
    page.get_by_role("button",name="Start timed test").click()
    browser_css.check_active_test(page)
    page.get_by_role("button",name="Submit now").click()
    page.get_by_role("heading",name="Topic breakdown").wait_for()
    browser_css.check_results(page)

    # Exercise the real optional-polish UI with a synthetic reviewed statement.
    analysis_url = "/api/analyses/" + aid
    source = "I built a script in order to test 12 local cases"
    revision = page.request.get(analysis_url).json()["revision"]
    assert page.request.patch(analysis_url,data={"action":"detail","section":"projects",
                                                "detail":source,"revision":revision}).ok
    nav.get_by_role("button",name="Analysis",exact=True).click()
    page.get_by_role("button",name="Continue to export",exact=False).click()
    page.get_by_role("button",name="Polish a bullet with AI").click()
    box = page.locator(".ai-box")
    box.get_by_text("OFFLINE SUGGESTION").wait_for()
    edited = box.locator(".stack-sm").filter(has=page.get_by_text(source,exact=True))
    edited.get_by_role("button",name="Approve wording for this target").click()
    page.get_by_text("Edit approved for this tailored version.").wait_for()
    page.get_by_label("PDF layout").select_option("professional")
    with page.expect_download() as approved_pdf:
        page.get_by_role("button",name="Download tailored PDF").click()
    written = "".join(p.extract_text() for p in PdfReader(approved_pdf.value.path()).pages)
    assert "Built a script to test 12 local cases." in written
    assert source not in page.request.get("/api/workspace").json()["profile"]["sections"]["projects"]


    with page.expect_response(lambda r: urlsplit(r.url).path == "/api/dashboard") as dashboard_response:
        nav.get_by_role("button", name="Dashboard").click()
    dashboard = dashboard_response.value.json()
    assert any(event["company"] == "Synthetic Lab" and event["next_date"] == interview_date
               for event in dashboard["applications"]["upcoming"]), dashboard["applications"]
    schedule = page.locator("section.panel").filter(has=page.get_by_role("heading", name="Next up"))
    event = schedule.locator(".list-row").filter(has=page.get_by_text("Synthetic Lab · Synthetic Java trainee", exact=True))
    event.get_by_text(interview_date, exact=True).wait_for()
    page.get_by_role("button", name="Active target: Phase 4 Java vacancy", exact=True).wait_for()
    milestones = page.get_by_role("list", name="Preparation milestones")
    assert "complete" in milestones.get_by_text("Generate roadmap").inner_text()
    assert "complete" in milestones.get_by_text("Submit practice test").inner_text()
    assert dashboard["roadmap"]["progress"]["done"] < dashboard["roadmap"]["progress"]["total"]
    page.get_by_text("Roadmap generated ·", exact=False).wait_for()


def run():
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["DATABASE_URL"] = "sqlite:///" + (Path(tmp) / "browser.db").as_posix()
        os.environ.update(OPENAI_API_KEY="", LLM_API_KEY="", LLM_BASE_URL="", JOBS_PROVIDER="")
        from .evidence import DEMO_RESUMES
        from .db import engine
        from .evidence import DEMO_JD
        from .serve import app

        with socket.socket() as sock:
            sock.bind(("127.0.0.1", int(os.getenv("PLACEMENT_SMOKE_PORT", "0"))))
            base = f"http://127.0.0.1:{sock.getsockname()[1]}"
            server = uvicorn.Server(uvicorn.Config(app, log_level="warning"))
            worker = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
            worker.start()
            try:
                with sync_playwright() as playwright:
                    browser = playwright.chromium.launch(channel=os.getenv("BROWSER_CHANNEL", "chrome") or None)
                    page = browser.new_page(base_url=base)
                    errors = []
                    console_errors = []
                    failed = []
                    statuses = []
                    api_codes = Counter()
                    started = {}
                    timings = defaultdict(list)

                    def response_seen(response):
                        path = urlsplit(response.url).path
                        if path.startswith("/api/"):
                            api_codes[response.status] += 1
                        if response.status >= 400:
                            statuses.append((path, response.status))
                        if path.startswith("/api/") and response.request in started:
                            timings[path].append(1000 * (perf_counter() - started.pop(response.request)))

                    page.on("request", lambda req: started.update({req: perf_counter()}))
                    page.on("response", response_seen)
                    page.on("requestfailed", lambda req: failed.append(urlsplit(req.url).path))
                    page.on("console", lambda msg: console_errors.append(msg.type) if msg.type == "error" else None)
                    page.on("pageerror", lambda error: errors.append(str(error)))
                    page.goto("/")
                    page.get_by_label("Email", exact=True).fill("new-student@example.invalid")
                    page.get_by_label("Password", exact=True).fill("Synthetic-Workspace-937")
                    page.get_by_role("button", name="Create account", exact=True).click()
                    page.get_by_role("heading", name="Add your résumé").wait_for()
                    nav = page.get_by_role("navigation").first
                    nav.get_by_role("button", name="Dashboard").click()
                    page.get_by_role("heading", name="Preparation overview").wait_for()
                    nav.get_by_role("button", name="Analysis").click()
                    page.get_by_text("Create your first comparison").wait_for()
                    nav.get_by_role("button", name="Roadmap").click()
                    page.get_by_text("Choose a target first").wait_for()
                    nav.get_by_role("button", name="Prepare").click()
                    for source in ("PLACEMENT_TEST_RESUME", "PLACEMENT_TEST_REFERENCE"):
                        if not os.getenv(source):
                            continue
                        from .evidence import project_blocks
                        with page.expect_response(lambda r: r.url.endswith("/api/upload")) as upload:
                            page.locator('input[type=file]').first.set_input_files(os.environ[source])
                        assert upload.value.ok
                        blocks = project_blocks(upload.value.json()["sections"]["projects"])
                        assert len(blocks) == 3, "Unexpected project count in private fixture"
                        if source == "PLACEMENT_TEST_RESUME":
                            assert all(any(line.startswith("Stack:") for line in b["lines"]) for b in blocks)
                        page.get_by_role("button", name="Back to source").click()
                    from .test_audit import synthetic_pdf
                    with page.expect_response(lambda r: r.url.endswith("/api/upload")) as uploaded:
                        page.locator('input[type=file]').first.set_input_files({
                            "name": "synthetic.pdf", "mimeType": "application/pdf", "buffer": synthetic_pdf()})
                    assert uploaded.value.json()["column_pages"] == [1]
                    page.get_by_role("button", name="Back to source").click()
                    page.get_by_label("Résumé text", exact=True).fill(DEMO_RESUMES[0])
                    page.get_by_role("button", name="Read my résumé").click()
                    page.get_by_role("heading", name="Check your résumé", level=1, exact=True).wait_for()
                    page.get_by_label("Missing details").fill("Built a synthetic testing tool for the library.")
                    page.get_by_role("button", name="Add to projects", exact=True).click()
                    page.get_by_role("button", name="Save résumé and choose target").click()
                    page.get_by_text("Top five roles by readiness").wait_for()
                    ranking = page.request.get("/api/profile/role-fit").json()
                    best = ranking["best"]
                    page.get_by_text("Top five roles by readiness", exact=True).click()
                    page.get_by_role("heading", name=f"{best['name']} · {best['readiness']:g}% readiness").wait_for()
                    compare = page.get_by_text("Compare all 37 roles", exact=True)
                    compare.focus()
                    page.keyboard.press("Enter")
                    page.get_by_label("Search roles").fill(best["name"])
                    card = page.locator(".fit-card").first
                    assert best["name"] in card.inner_text()
                    assert f'{best["readiness"]:g}% readiness' in card.inner_text()
                    page.get_by_label("Readiness band").select_option(best["band"])
                    page.set_viewport_size({"width": 390, "height": 844})
                    card.get_by_text(f"Evidence and next steps for {best['name']}").click()
                    excerpt = card.locator("blockquote").first
                    excerpt.wait_for()
                    excerpt.evaluate("(node) => node.textContent = 'Synthetic implementation detail '.repeat(15) + 'x'.repeat(250)")
                    for width in (390, 1280):
                        page.set_viewport_size({"width": width, "height": 844})
                        assert excerpt.evaluate("node => node.scrollWidth <= node.clientWidth")
                        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                    page.set_viewport_size({"width": 1280, "height": 820})
                    saved_profile = page.request.get("/api/workspace").json()["profile"]
                    assert saved_profile["raw"] == DEMO_RESUMES[0]
                    assert "Built a synthetic testing tool for the library." in saved_profile["sections"]["projects"]
                    page.get_by_label("Job title (required)", exact=True).fill("Library developer")
                    page.get_by_label("Job description text (required)", exact=True).fill(DEMO_JD)
                    page.get_by_role("button", name="Review job requirements").click()
                    page.get_by_role("button", name="Compare with my résumé").click()
                    page.get_by_text("Evidence-based readiness", exact=False).first.click()
                    page.get_by_text("Simulate a skill improvement").click()
                    box = page.get_by_role("checkbox").first
                    box.check()
                    page.get_by_label("Compare another career path").select_option("data-analyst")
                    page.get_by_role("button", name="Calculate projection").click()
                    page.get_by_text("Simulated coverage", exact=False).wait_for()
                    page.get_by_text("Data Analyst · Current", exact=False).wait_for()
                    page.get_by_role("button", name="Evidence", exact=True).click()
                    page.get_by_text("Evidence by project").wait_for()
                    page.get_by_role("button", name="Live interview", exact=False).click()
                    page.get_by_text("Practice a written answer").click()
                    browser_css.check_buttons_and_badges(page)
                    page.get_by_label("Your answer").fill("During a project I built a Python service for 200 users.")
                    page.get_by_role("button", name="Check answer structure").click()
                    page.get_by_text("Context, Action, Outcome", exact=False).wait_for()
                    page.get_by_text("Offline coaching", exact=False).wait_for()
                    page.set_viewport_size({"width": 390, "height": 844})
                    menu = page.get_by_role("button", name="Open navigation")
                    menu.click()
                    page.keyboard.press("Escape")
                    menu.wait_for()
                    menu.click()
                    page.get_by_role("button", name="Analysis", exact=False).first.click()
                    page.get_by_text("Simulate a skill improvement").wait_for()
                    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                    phase4_journey(page)
                    assert not errors, errors
                    print("Test process / port / bundle:", os.getpid(), base, page.locator('script[type="module"]').first.get_attribute("src"))
                    print("API response codes:", dict(api_codes))
                    print("HTTP errors:", statuses, "transport failures:", failed,
                          "console error count:", len(console_errors), "page exceptions:", len(errors))
                    for path in ("/api/upload", "/api/profile/role-fit", "/api/analyses", "/api/workspace"):
                        if timings[path]:
                            print(path, "requests", len(timings[path]), "median ms", round(median(timings[path])))
                    assert all(item == ("/api/workspace", 401) for item in statuses), statuses
                    assert not failed, failed
                    assert len(console_errors) <= len(statuses), console_errors
                    browser.close()
            finally:
                server.should_exit = True
                worker.join(timeout=10)
                engine.dispose()
    print("PASS: compiled Analysis, readiness projection, cross-role comparison, project evidence, interview feedback mobile navigation, JD review, target revisions and profile refresh.")


if __name__ == "__main__":
    run()
