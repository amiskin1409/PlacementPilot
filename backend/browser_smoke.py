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
        from .demo import PASSWORD, seed
        from .db import engine
        from .evidence import DEMO_JD, parse_target
        from .serve import app

        seed()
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
                    assert page.request.post("/api/auth/login", data={"email": "asha@demo.local", "password": PASSWORD}).ok
                    assert page.request.post("/api/analyses", data={
                        "title": "Synthetic target", "kind": "Placement notice", "raw": DEMO_JD,
                        "target": parse_target(DEMO_JD),
                    }).ok
                    page.goto("/")
                    page.get_by_role("button", name="Analysis", exact=False).first.click()
                    page.get_by_text("Evidence-based readiness", exact=False).first.click()
                    page.get_by_text("Simulate a skill improvement").click()
                    box = page.get_by_role("checkbox").first
                    box.check()
                    assert "Simulated coverage" in page.locator('[aria-live="polite"]').all_text_contents()[-1]
                    page.get_by_role("button", name="Evidence", exact=True).click()
                    page.get_by_text("Evidence by project").wait_for()
                    page.get_by_role("button", name="Live interview", exact=False).click()
                    page.get_by_text("Practice a written answer").click()
                    page.get_by_label("Your answer").fill("During a project I built a Python service for 200 users.")
                    page.get_by_role("button", name="Check answer structure").click()
                    page.get_by_text("Context, Action, Outcome", exact=False).wait_for()
                    assert not errors, errors
                    browser.close()
            finally:
                server.should_exit = True
                worker.join(timeout=10)
                engine.dispose()
    print("PASS: compiled Analysis, keyword simulation, project evidence and written interview feedback.")


if __name__ == "__main__":
    run()
