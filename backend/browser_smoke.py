"""Headless smoke test against the compiled client and an isolated SQLite workspace."""
import os
import socket
import tempfile
import threading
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
            sock.bind(("127.0.0.1", 0))
            base = f"http://127.0.0.1:{sock.getsockname()[1]}"
            server = uvicorn.Server(uvicorn.Config(app, log_level="warning"))
            worker = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
            worker.start()
            try:
                with sync_playwright() as playwright:
                    browser = playwright.chromium.launch(channel=os.getenv("BROWSER_CHANNEL", "chrome"))
                    page = browser.new_page(base_url=base)
                    errors = []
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
                    page.get_by_label("Résumé text", exact=True).fill(DEMO_RESUMES[0])
                    page.get_by_role("button", name="Read my résumé").click()
                    page.get_by_role("heading", name="Check your résumé", level=1, exact=True).wait_for()
                    page.get_by_role("button", name="Save résumé and choose target").click()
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
                    browser.close()
            finally:
                server.should_exit = True
                worker.join(timeout=10)
                engine.dispose()
    print("PASS: compiled Analysis, readiness projection, cross-role comparison, project evidence, interview feedback and mobile navigation.")


if __name__ == "__main__":
    run()
