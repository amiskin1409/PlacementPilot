"""Headless smoke test against the compiled client and an isolated SQLite workspace."""
import os
import socket
import tempfile
import threading
from time import perf_counter
from urllib.parse import urlsplit
from collections import defaultdict
from statistics import median
from pathlib import Path

import uvicorn
from playwright.sync_api import sync_playwright


def run():
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["DATABASE_URL"] = "sqlite:///" + (Path(tmp) / "browser.db").as_posix()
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
                    started = {}
                    timings = defaultdict(list)

                    def response_seen(response):
                        path = urlsplit(response.url).path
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
                    page.get_by_label("Your answer").fill("During a project I built a Python service for 200 users.")
                    page.get_by_role("button", name="Check answer structure").click()
                    page.get_by_text("Context, Action, Outcome", exact=False).wait_for()
                    page.set_viewport_size({"width": 390, "height": 844})
                    menu = page.get_by_role("button", name="Open navigation")
                    menu.click()
                    page.keyboard.press("Escape")
                    menu.wait_for()
                    menu.click()
                    page.get_by_role("button", name="Analysis", exact=False).first.click()
                    page.get_by_text("Simulate a skill improvement").wait_for()
                    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                    assert not errors, errors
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
    print("PASS: compiled Analysis, readiness projection, cross-role comparison, project evidence, interview feedback and mobile navigation.")


if __name__ == "__main__":
    run()
