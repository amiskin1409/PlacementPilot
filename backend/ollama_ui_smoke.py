"""Phase 15D.2 browser verification and screenshots.

Starts the application with an isolated SQLite database and the compiled client,
exercises the optional-AI UI using the real local Ollama model (plus a rules-only
reload), and writes screenshots to local_tests/phase15d2-integration/.
"""
from __future__ import annotations

import json
import os
import re
import socket
import sys
import tempfile
import threading
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
SHOTS = ROOT / "local_tests" / "phase15d2-integration"
SHOTS.mkdir(parents=True, exist_ok=True)
RESULTS = ROOT / "local_tests" / "phase15d2-ui-results.json"


def run() -> int:
    os.environ["PYTHON_DOTENV_DISABLED"] = "1"
    import uvicorn
    from playwright.sync_api import sync_playwright

    from backend.requirements_parser import parse_target
    from backend.test_phase4 import JAVA, RESUME

    with tempfile.TemporaryDirectory() as tmp:
        os.environ["DATABASE_URL"] = "sqlite:///" + (Path(tmp) / "phase15d2-ui.db").as_posix()
        for key in ("OPENAI_API_KEY", "LLM_API_KEY", "OPENAI_BASE_URL", "OPENAI_MODEL", "JOBS_PROVIDER"):
            os.environ.pop(key, None)
        os.environ["LLM_BASE_URL"] = "http://127.0.0.1:11434/v1"
        os.environ["LLM_MODEL"] = "qwen2.5:1.5b"
        from backend import llm
        from backend.db import engine
        from backend.serve import app

        results: dict = {"screenshots": [], "checks": {}}

        def shot(page, name: str):
            page.screenshot(path=str(SHOTS / name), full_page=False)
            results["screenshots"].append(name)

        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            base = f"http://127.0.0.1:{sock.getsockname()[1]}"
            server = uvicorn.Server(uvicorn.Config(app, log_level="warning"))
            worker = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
            worker.start()
            try:
                with sync_playwright() as playwright:
                    browser = playwright.chromium.launch(channel=os.getenv("BROWSER_CHANNEL", "chrome") or None)
                    page = browser.new_page(base_url=base)
                    console_errors: list[str] = []
                    page_errors: list[str] = []
                    failed: list[str] = []
                    statuses: Counter = Counter()
                    page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                    page.on("pageerror", lambda err: page_errors.append(str(err)))
                    page.on("requestfailed", lambda req: failed.append(urlsplit(req.url).path))
                    page.on("response", lambda res: statuses.update([res.status]) if "/api/" in res.url else None)

                    page.set_viewport_size({"width": 1280, "height": 900})
                    page.goto("/")
                    page.get_by_label("Email", exact=True).fill("phase15d2-ui@example.invalid")
                    page.get_by_label("Password", exact=True).fill("Synthetic-Only-9382")
                    page.get_by_role("button", name="Create account", exact=True).click()
                    nav = page.get_by_role("navigation").first
                    nav.wait_for()

                    # Seed a synthetic saved master résumé and one reviewed analysis via API.
                    upload = page.request.post("/api/upload", multipart={
                        "file": {"name": "synthetic.txt", "mimeType": "text/plain", "buffer": RESUME.encode()},
                    })
                    assert upload.ok
                    uploaded = upload.json()
                    saved = page.request.put("/api/profile", data=uploaded)
                    assert saved.ok
                    created = page.request.post("/api/analyses", data={
                        "title": "Synthetic Phase 15D.2 UI target", "kind": "Placement notice",
                        "raw": JAVA, "target": parse_target(JAVA),
                    })
                    assert created.ok
                    analysis_id = created.json()["id"]
                    page.reload()
                    nav = page.get_by_role("navigation").first
                    nav.wait_for()
                    page.get_by_text("Preparation overview", exact=False).wait_for()
                    results["checks"]["seeded_analysis"] = analysis_id

                    # --- Summary suggestion: original vs suggested, evidence, edit, reject, approve into draft only.
                    nav.get_by_role("button", name="Prepare").click()
                    page.get_by_role("button", name="Back to résumé").click()
                    page.get_by_role("heading", name="Check your résumé", level=1, exact=True).wait_for()
                    panel = page.locator("details.ai-panel")
                    page.get_by_text("Optional: generate a summary suggestion", exact=True).click()
                    panel.wait_for()
                    assert panel.locator(".ai-row button").is_enabled()

                    def generate_summary():
                        for _ in range(4):
                            button = panel.locator(".ai-row button")
                            button.wait_for()
                            if button.is_disabled():
                                page.wait_for_timeout(250)
                                continue
                            button.click()
                            page.wait_for_selector("details.ai-panel .summary-suggestion, details.ai-panel .error", timeout=40000)
                            if panel.locator(".summary-suggestion").count() and panel.locator(".summary-suggestion").is_visible():
                                return
                            page.wait_for_timeout(300)
                        raise AssertionError("Summary suggestion did not become available after retries")

                    generate_summary()
                    suggested = panel.get_by_label("Suggested summary text").input_value().strip()
                    assert suggested
                    source_count = panel.locator(".summary-sources li").count()
                    assert source_count >= 1
                    assert "No summary yet." in panel.inner_text()
                    master_before = page.request.get("/api/workspace").json()["profile"]
                    assert not any(line.strip() for line in master_before["sections"].get("summary", []))

                    page.get_by_role("button", name="Light theme").click()
                    assert page.evaluate("document.documentElement.dataset.theme") == "light"
                    panel.scroll_into_view_if_needed()
                    page.wait_for_timeout(150)
                    shot(page, "01-summary-suggestion-desktop-light.png")

                    page.get_by_role("button", name="Dark theme").click()
                    assert page.evaluate("document.documentElement.dataset.theme") == "dark"
                    page.wait_for_timeout(150)
                    shot(page, "02-summary-suggestion-desktop-dark.png")
                    page.get_by_role("button", name="Light theme").click()

                    page.set_viewport_size({"width": 390, "height": 844})
                    panel.scroll_into_view_if_needed()
                    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                    page.wait_for_timeout(150)
                    shot(page, "03-summary-suggestion-mobile-light.png")
                    page.set_viewport_size({"width": 1280, "height": 900})

                    # Reject discards without changing the draft or master.
                    panel.get_by_role("button", name="Reject", exact=True).click()
                    assert panel.locator(".summary-suggestion").count() == 0
                    summary_draft = page.locator('fieldset.wizard-fields textarea[aria-label="summary"]')
                    assert not summary_draft.input_value().strip()

                    # Approve only edits the local draft; the master stays unchanged until explicit save.
                    generate_summary()
                    edited = panel.get_by_label("Suggested summary text").input_value().strip() + " Synthetic approval edit."
                    panel.get_by_label("Suggested summary text").fill(edited)
                    panel.get_by_role("button", name="Use suggestion in draft").click()
                    page.get_by_text("Suggestion added to your draft.", exact=False).wait_for()
                    assert summary_draft.input_value() == edited
                    master_after = page.request.get("/api/workspace").json()["profile"]
                    assert master_after == master_before
                    results["checks"]["summary"] = {
                        "suggested_length": len(suggested),
                        "sources": source_count,
                        "edited_in_draft": True,
                        "rejected_cleanly": True,
                        "master_unchanged_before_explicit_save": master_after == master_before,
                    }

                    # --- Learning recommendations: 409 handling, real load, source label and planner authority.
                    nav.get_by_role("button", name="Analysis").click()
                    page.get_by_role("button", name="Skill gaps", exact=True).click()
                    page.get_by_role("button", name="Calculate preparation strategy").wait_for()
                    page.get_by_role("button", name="Calculate preparation strategy").click()
                    page.get_by_text("Learning recommendations", exact=True).wait_for()
                    page.get_by_role("button", name="Show learning recommendations").wait_for()

                    page.route("**/api/ai/learning", lambda route: route.fulfill(
                        status=409, content_type="application/json",
                        body=json.dumps({"detail": "The reviewed target changed. Reopen the preparation plan."}),
                    ))
                    page.get_by_role("button", name="Show learning recommendations").click()
                    page.get_by_text("The reviewed target changed. Reopen this analysis and recalculate the plan.", exact=False).wait_for()
                    assert page.locator(".learning-list").count() == 0
                    page.unroute("**/api/ai/learning")

                    llm._calls.clear()
                    with page.expect_response(lambda r: urlsplit(r.url).path == "/api/ai/learning") as learn_response:
                        page.get_by_role("button", name="Show learning recommendations").click()
                    learning = learn_response.value.json()
                    assert learn_response.value.status == 200
                    learning_panel = page.locator("section.panel").filter(has=page.get_by_text("Learning recommendations", exact=True))
                    label = "AI-assisted ranking" if learning["provider"] == "llm" else "Deterministic planner order"
                    learning_panel.get_by_text(label, exact=False).wait_for()
                    for item in learning["recommendations"]:
                        learning_panel.get_by_text(item["skill"], exact=True).wait_for()
                    learning_panel.get_by_text("Priority", exact=False).first.wait_for()
                    assert "The planner chooses activities and owns hours" in learning_panel.inner_text()
                    assert learning_panel.locator(".learning-list li").count() == len(learning["recommendations"])
                    learning_panel.scroll_into_view_if_needed()
                    page.wait_for_timeout(150)
                    shot(page, "04-learning-recommendations-desktop-light.png")

                    page.set_viewport_size({"width": 390, "height": 844})
                    learning_panel.scroll_into_view_if_needed()
                    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                    page.wait_for_timeout(150)
                    shot(page, "05-learning-recommendations-mobile-light.png")
                    page.set_viewport_size({"width": 1280, "height": 900})
                    results["checks"]["learning"] = {
                        "provider": learning["provider"],
                        "label": label,
                        "recommendations": len(learning["recommendations"]),
                        "first_skill": learning["recommendations"][0]["skill"] if learning["recommendations"] else None,
                        "handled_409": True,
                        "planner_authority_text": True,
                    }

                    # --- Requirement hints: review clauses, canonical/uncertain UI states.
                    nav.get_by_role("button", name="Dashboard").click()
                    page.get_by_text("Preparation overview", exact=False).wait_for()
                    nav.get_by_role("button", name="Prepare").click()
                    notice = ("Required: Python and SQL.\n"
                              "Preferred: Docker and/or Kubernetes for deployments.\n"
                              "Good communication and customer operations are expected.")
                    page.get_by_label("Job description text (required)", exact=True).wait_for()
                    page.get_by_label("Job title (required)", exact=True).fill("Synthetic notice review")
                    page.get_by_label("Job description text (required)", exact=True).fill(notice)
                    page.get_by_role("button", name="Review job requirements").click()
                    page.get_by_role("button", name="Check clauses with local AI").wait_for()
                    hints = None
                    requirement_attempts = 0
                    review_button = page.get_by_role("button", name=re.compile(r"Check clauses"))
                    for requirement_attempts in range(1, 5):
                        llm._calls.clear()
                        with page.expect_response(lambda r: urlsplit(r.url).path == "/api/ai/requirements") as req_response:
                            review_button.click()
                        assert req_response.value.status == 200
                        hints = req_response.value.json()
                        if hints["suggestions"]:
                            break
                        page.wait_for_timeout(300)
                    assert hints and hints["suggestions"], hints
                    assert all(item["skill"].casefold() not in {"backend services", "customer operations", "good communication"}
                               for item in hints["suggestions"])
                    assert all(item.get("canonical") == item["skill"] for item in hints["suggestions"])
                    page.locator(".ai-match").first.wait_for()
                    page.locator("p[role='status']").filter(
                        has=page.get_by_text("AI-assisted review", exact=False)
                    ).or_(page.locator("p[role='status']").filter(has=page.get_by_text("No confident skill matches", exact=False))
                           ).or_(page.locator("p[role='status']").filter(has=page.get_by_text("AI suggestions unavailable", exact=False))).first.wait_for()
                    page.locator(".ai-match").first.scroll_into_view_if_needed()
                    page.wait_for_timeout(150)
                    shot(page, "06-requirement-hints-desktop-light.png")

                    required_box = page.locator('fieldset.wizard-fields textarea[aria-label="required"]')
                    preferred_box = page.locator('fieldset.wizard-fields textarea[aria-label="preferred"]')
                    before_fields = required_box.input_value().splitlines() + preferred_box.input_value().splitlines()
                    uncertain_note = page.locator(".ai-note").filter(has_text="Needs your judgement")
                    if uncertain_note.count():
                        uncertain_note.scroll_into_view_if_needed()
                        page.wait_for_timeout(150)
                        shot(page, "06b-requirement-uncertain-desktop-light.png")
                        assert not any(line.strip().startswith(("customer operations", "Good communication"))
                                       for line in before_fields)
                    add_index = next(
                        index for index, item in enumerate(hints["suggestions"])
                        if item["skill"] not in before_fields
                    )
                    added_skill = hints["suggestions"][add_index]["skill"]
                    assert added_skill not in before_fields
                    match = page.locator(".ai-match").nth(add_index)
                    match.get_by_role("button", name="Add as preferred").click()
                    assert added_skill in preferred_box.input_value().splitlines()
                    assert match.get_by_role("button", name="Add as preferred").is_disabled()
                    results["checks"]["requirements"] = {
                        "mode": hints["mode"],
                        "attempts": requirement_attempts,
                        "suggestions": hints["suggestions"],
                        "uncertain": hints.get("uncertain", []),
                        "canonical_skills_only": True,
                        "explicit_add_to_preferred": added_skill,
                        "not_auto_added_before_click": True,
                    }

                    # --- Interview coaching: reviewed target requirements linked into feedback.
                    nav.get_by_role("button", name="Interview").click()
                    page.get_by_text("60-second drill", exact=True).wait_for()
                    page.get_by_text("Practice a written answer", exact=True).click()
                    page.get_by_label("Your answer").fill(
                        "When two requests arrived, I thought about the problem and we discussed options carefully."
                    )
                    llm._calls.clear()
                    with page.expect_response(lambda r: urlsplit(r.url).path == "/api/interview/feedback") as fb_response:
                        page.get_by_role("button", name="Check answer structure").click()
                    feedback = fb_response.value.json()
                    assert fb_response.value.status == 200
                    assert feedback["target"]["reviewed"] is True and "SQL" in feedback["target"]["skills"]
                    page.get_by_text("Reviewed target requirements used for relevance", exact=False).wait_for()
                    provider_label = "AI-selected coaching priority" if feedback["provider"] == "llm" else "Offline coaching"
                    page.get_by_text(provider_label, exact=False).wait_for()
                    page.get_by_text("Reviewed target requirements used for relevance", exact=False).scroll_into_view_if_needed()
                    page.wait_for_timeout(150)
                    shot(page, "07-interview-coaching-desktop-light.png")
                    results["checks"]["feedback"] = {
                        "provider": feedback["provider"], "target": feedback["target"],
                        "signals": feedback["signals"], "suggestions": feedback["suggestions"],
                    }

                    # --- Rules-only reload: availability, summary disabled, planner remains usable offline.
                    for key in ("LLM_BASE_URL", "LLM_MODEL"):
                        os.environ.pop(key, None)
                    llm._calls.clear()
                    page.reload()
                    nav = page.get_by_role("navigation").first
                    nav.wait_for()
                    page.get_by_text("Rules only", exact=True).wait_for()
                    nav.get_by_role("button", name="Prepare").click()
                    page.get_by_role("button", name="Back to résumé").click()
                    page.get_by_role("heading", name="Check your résumé", level=1, exact=True).wait_for()
                    panel = page.locator("details.ai-panel")
                    page.get_by_text("Optional: generate a summary suggestion", exact=True).click()
                    panel.get_by_text("Local AI is off. Write your own summary", exact=False).wait_for()
                    assert panel.locator(".ai-row button").is_disabled()
                    manual = page.locator('fieldset.wizard-fields textarea[aria-label="summary"]')
                    manual.fill("Synthetic manual summary written offline.")
                    assert manual.input_value() == "Synthetic manual summary written offline."
                    panel.scroll_into_view_if_needed()
                    page.wait_for_timeout(150)
                    shot(page, "08-rules-only-resume-desktop-light.png")

                    nav.get_by_role("button", name="Analysis").click()
                    page.get_by_role("button", name="Skill gaps", exact=True).click()
                    page.get_by_role("button", name="Calculate preparation strategy").click()
                    page.get_by_role("button", name="Show learning recommendations").wait_for()
                    learning_panel = page.locator("section.panel").filter(has=page.get_by_text("Learning recommendations", exact=True))
                    learning_panel.get_by_text("Local AI is off. The deterministic planner order above stays fully available.", exact=False).wait_for()
                    assert learning_panel.locator(".ai-row button").is_disabled()
                    assert page.get_by_text("Preparation strategy", exact=True).is_visible()
                    learning_panel.scroll_into_view_if_needed()
                    page.wait_for_timeout(150)
                    shot(page, "09-rules-only-planner-desktop-light.png")
                    results["checks"]["rules_only"] = {
                        "sidebar_badge": "Rules only",
                        "summary_button_disabled": True,
                        "manual_summary_editable": True,
                        "planner_offline_available": True,
                        "learning_button_disabled": True,
                    }

                    # Theme switching includes System; verify it resolves cleanly.
                    page.get_by_role("button", name="System theme").click()
                    assert page.evaluate("document.documentElement.dataset.themePref") == "system"
                    assert page.evaluate("document.documentElement.dataset.theme") in {"light", "dark"}
                    page.get_by_role("button", name="Light theme").click()
                    results["checks"]["themes"] = {"light": True, "dark": True, "system": True}
                    results["checks"]["console_errors"] = console_errors
                    results["checks"]["page_errors"] = page_errors
                    results["checks"]["failed_requests"] = failed
                    results["checks"]["api_statuses"] = {str(k): v for k, v in sorted(statuses.items())}
                    assert not page_errors, page_errors
                    assert not failed, failed
                    unexpected_console = [
                        message for message in console_errors
                        if "401 (Unauthorized)" not in message
                        and "409 (Conflict)" not in message
                        and "503 (Service Unavailable)" not in message
                    ]
                    results["checks"]["console_errors"] = console_errors
                    results["checks"]["expected_console_errors_only"] = not unexpected_console
                    assert not unexpected_console, unexpected_console
                    browser.close()
            finally:
                server.should_exit = True
                worker.join(timeout=10)
                engine.dispose()

        RESULTS.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
        print(json.dumps(results, indent=2, ensure_ascii=False))
        print("PASS: Phase 15D.2 UI verification and screenshots written to", SHOTS)
        return 0


if __name__ == "__main__":
    raise SystemExit(run())
