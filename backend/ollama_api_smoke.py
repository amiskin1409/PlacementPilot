"""Phase 15D.2 synthetic API verification for optional local AI integration.

Run with the repository virtual environment:
    .venv/Scripts/python.exe -m backend.ollama_api_smoke

Stages:
  1. Real local Ollama (`http://127.0.0.1:11434/v1`, qwen2.5:1.5b)
  2. AI disabled (no provider environment)
  3. Provider unavailable (closed loopback port)
  4. Malformed provider responses (loopback fixture server)
  5. Provider timeout (loopback fixture server)
  6. Cross-user isolation

All data is synthetic. No environment values are persisted.
"""
from __future__ import annotations

import json
import os
import socket
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
OUT = ROOT / "local_tests" / "phase15d2-api-results.json"


def _clear_ai_env() -> None:
    for key in list(os.environ):
        if key.startswith("LLM_") or key in {"OPENAI_API_KEY", "OPENAI_BASE_URL", "OPENAI_MODEL"}:
            os.environ.pop(key, None)


def _fake_server(mode: str):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            self.rfile.read(length)
            if mode == "sleep":
                time.sleep(9)
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                try:
                    self.wfile.write(b'{"choices":[{"message":{"content":"{}"}}]}')
                except OSError:
                    pass
                return
            bodies = {
                "malformed-content": {"choices": [{"message": {"content": "not json"}}]},
                "malformed-envelope": {"unexpected": True},
            }
            body = json.dumps(bodies["malformed-content" if mode == "malformed" else "malformed-envelope"]).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, f"http://127.0.0.1:{server.server_address[1]}/v1"


def _closed_base() -> str:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    return f"http://127.0.0.1:{port}/v1"


def main() -> int:
    tmp = tempfile.TemporaryDirectory()
    os.environ["DATABASE_URL"] = "sqlite:///" + (Path(tmp.name) / "phase15d2.db").as_posix()
    _clear_ai_env()
    for key in ("JOBS_PROVIDER", "ADZUNA_APP_ID", "ADZUNA_APP_KEY", "RAPIDAPI_KEY", "JOOBLE_KEY"):
        os.environ.pop(key, None)

    os.environ["PYTHON_DOTENV_DISABLED"] = "1"
    from fastapi.testclient import TestClient
    from backend import db, llm, main
    from backend.requirements_parser import parse_target
    from backend.test_phase4 import JAVA, RESUME

    OUT.parent.mkdir(parents=True, exist_ok=True)
    db.migrate()
    results: dict = {"stages": {}}

    def call(client, method, path, **kwargs):
        start = time.perf_counter()
        response = client.request(method, path, **kwargs)
        elapsed = round((time.perf_counter() - start) * 1000, 1)
        try:
            body = response.json()
        except Exception:
            body = response.text
        return response, body, elapsed

    def reset_budget():
        llm._calls.clear()

    try:
        with TestClient(main.app) as client:
            email = "phase15d2@example.invalid"
            password = "Synthetic-Only-4827"
            assert client.post("/api/auth/register", json={"email": email, "password": password}).is_success
            uploaded = client.post("/api/upload", files={"file": ("synthetic.txt", RESUME, "text/plain")}).json()
            assert client.put("/api/profile", json=uploaded).is_success
            master_before = client.get("/api/workspace").json()["profile"]

            fields = parse_target(JAVA)
            analysis = client.post("/api/analyses", json={
                "title": "Synthetic Phase 15D.2 target", "kind": "Placement notice",
                "raw": JAVA, "target": fields,
            }).json()
            aid = analysis["id"]
            clauses = [
                "Required: Python and backend services for customer operations.",
                "Deploy services with Kubernetes or Docker.",
                "Docker is not required.",
                "Good communication is expected.",
            ]
            question = "Two requests try to reserve the last seat. How would you prevent a double booking?"
            answer = "When two requests arrived, I thought about the problem and we discussed options carefully."
            sections = master_before["sections"]

            # 1. Real local Ollama
            reset_budget()
            _clear_ai_env()
            os.environ.update(LLM_BASE_URL="http://127.0.0.1:11434/v1", LLM_MODEL="qwen2.5:1.5b")
            r_status, status_body, ms_status = call(client, "GET", "/api/ai/status")
            summary_attempts = 0
            while True:
                summary_attempts += 1
                r_sum, sum_body, ms_sum = call(client, "POST", "/api/profile/summary-suggestion", json={"sections": sections})
                if r_sum.status_code == 200 or summary_attempts >= 3:
                    break
            r_req, req_body, ms_req = call(client, "POST", "/api/ai/requirements", json={"clauses": clauses})
            r_learn, learn_body, ms_learn = call(client, "POST", "/api/ai/learning", json={"analysis_id": aid, "revision": 0})
            r_fb, fb_body, ms_fb = call(client, "POST", "/api/interview/feedback", json={
                "role": "software-engineer", "question": question, "answer": answer, "analysis_id": aid,
            })
            r_polish, polish_body, ms_polish = call(client, "POST", "/api/ai/polish", json={
                "lines": ["I built a Python service in order to test 12 synthetic cases."], "role": "software-engineer",
            })
            master_after = client.get("/api/workspace").json()["profile"]
            assert status_body.get("enabled") is True and status_body.get("provider") == "llm"
            if not (r_sum.status_code == 200 and sum_body.get("requires_approval") is True):
                raise AssertionError(f"summary fallback: status={r_sum.status_code} body={sum_body} attempts={summary_attempts}")
            assert sum_body.get("provider") == "llm" and sum_body.get("text")
            assert all(isinstance(pair, list) and len(pair) == 2 for pair in sum_body.get("sources", []))
            assert r_req.status_code == 200 and req_body["mode"] in {"hybrid", "fallback"}
            assert all(item["skill"] not in {"backend services", "customer operations"} for item in req_body["suggestions"])
            assert all("Docker is not required." != item["clause"] for item in req_body["suggestions"])
            assert r_learn.status_code == 200 and learn_body["provider"] in {"llm", "rules"}
            assert all("priority" in item and "explanation" in item for item in learn_body["recommendations"])
            assert r_fb.status_code == 200 and fb_body["target"]["reviewed"] is True
            assert "SQL" in fb_body["target"]["skills"]
            assert r_polish.status_code == 200 and polish_body["provider"] in {"llm", "rules"}
            assert master_after == master_before, "Summary suggestion must not mutate the master profile"
            results["stages"]["real_ollama"] = {
                "status": {"status": r_status.status_code, "body": status_body, "ms": ms_status},
                "summary_suggestion": {"status": r_sum.status_code, "attempts": summary_attempts,
                                       "provider": sum_body.get("provider"),
                                       "text": sum_body.get("text"), "sources": sum_body.get("sources"),
                                       "requires_approval": sum_body.get("requires_approval"), "ms": ms_sum},
                "requirements": {"status": r_req.status_code, "mode": req_body.get("mode"),
                                 "suggestions": req_body.get("suggestions"), "uncertain": req_body.get("uncertain"),
                                 "ms": ms_req},
                "learning": {"status": r_learn.status_code, "provider": learn_body.get("provider"),
                             "budget": learn_body.get("budget"), "recommendations": learn_body.get("recommendations"),
                             "ms": ms_learn},
                "interview_feedback": {"status": r_fb.status_code, "provider": fb_body.get("provider"),
                                       "target": fb_body.get("target"), "signals": fb_body.get("signals"),
                                       "suggestions": fb_body.get("suggestions"), "ms": ms_fb},
                "polish": {"status": r_polish.status_code, "provider": polish_body.get("provider"),
                           "suggestions": polish_body.get("suggestions"), "ms": ms_polish},
                "master_unchanged": master_after == master_before,
            }

            # 2. AI disabled
            reset_budget()
            _clear_ai_env()
            r_status, status_body, ms_status = call(client, "GET", "/api/ai/status")
            r_sum, sum_body, ms_sum = call(client, "POST", "/api/profile/summary-suggestion", json={"sections": sections})
            r_req, req_body, ms_req = call(client, "POST", "/api/ai/requirements", json={"clauses": clauses})
            r_learn, learn_body, ms_learn = call(client, "POST", "/api/ai/learning", json={"analysis_id": aid, "revision": 0})
            r_fb, fb_body, ms_fb = call(client, "POST", "/api/interview/feedback", json={
                "role": "software-engineer", "question": question, "answer": answer, "analysis_id": aid,
            })
            assert status_body == {"enabled": False, "availability": "off", "provider": "rules", "model": status_body["model"]}
            assert r_sum.status_code == 503
            assert req_body == {"mode": "offline", "suggestions": [], "uncertain": []}
            assert learn_body["provider"] == "rules" and learn_body["enabled"] is False
            assert fb_body["provider"] == "rules" and fb_body["target"]["reviewed"] is True
            results["stages"]["ai_disabled"] = {
                "status": {"status": r_status.status_code, "body": status_body, "ms": ms_status},
                "summary_suggestion": {"status": r_sum.status_code, "detail": sum_body.get("detail"), "ms": ms_sum},
                "requirements": {"status": r_req.status_code, "body": req_body, "ms": ms_req},
                "learning": {"status": r_learn.status_code, "provider": learn_body.get("provider"),
                             "enabled": learn_body.get("enabled"), "ms": ms_learn},
                "interview_feedback": {"status": r_fb.status_code, "provider": fb_body.get("provider"), "ms": ms_fb},
            }

            # 3. Provider unavailable
            reset_budget()
            _clear_ai_env()
            os.environ.update(LLM_BASE_URL=_closed_base(), LLM_MODEL="qwen2.5:1.5b")
            r_status, status_body, ms_status = call(client, "GET", "/api/ai/status")
            r_sum, sum_body, ms_sum = call(client, "POST", "/api/profile/summary-suggestion", json={"sections": sections})
            r_req, req_body, ms_req = call(client, "POST", "/api/ai/requirements", json={"clauses": clauses})
            r_learn, learn_body, ms_learn = call(client, "POST", "/api/ai/learning", json={"analysis_id": aid, "revision": 0})
            r_fb, fb_body, ms_fb = call(client, "POST", "/api/interview/feedback", json={
                "role": "software-engineer", "question": question, "answer": answer, "analysis_id": aid,
            })
            assert status_body.get("enabled") is False and status_body["availability"] == "unavailable"
            assert r_sum.status_code == 503
            assert req_body["mode"] == "fallback"
            assert learn_body["provider"] == "rules"
            assert fb_body["provider"] == "rules"
            results["stages"]["provider_unavailable"] = {
                "status": {"status": r_status.status_code, "body": status_body, "ms": ms_status},
                "summary_suggestion": {"status": r_sum.status_code, "detail": sum_body.get("detail"), "ms": ms_sum},
                "requirements": {"status": r_req.status_code, "body": req_body, "ms": ms_req},
                "learning": {"status": r_learn.status_code, "provider": learn_body.get("provider"), "ms": ms_learn},
                "interview_feedback": {"status": r_fb.status_code, "provider": fb_body.get("provider"), "ms": ms_fb},
            }

            # 4. Malformed provider responses
            reset_budget()
            fake_malformed, base_malformed = _fake_server("malformed")
            try:
                _clear_ai_env()
                os.environ.update(LLM_BASE_URL=base_malformed, LLM_MODEL="qwen2.5:1.5b")
                r_sum, sum_body, ms_sum = call(client, "POST", "/api/profile/summary-suggestion", json={"sections": sections})
                r_req, req_body, ms_req = call(client, "POST", "/api/ai/requirements", json={"clauses": clauses})
                r_learn, learn_body, ms_learn = call(client, "POST", "/api/ai/learning", json={"analysis_id": aid, "revision": 0})
                r_fb, fb_body, ms_fb = call(client, "POST", "/api/interview/feedback", json={
                    "role": "software-engineer", "question": question, "answer": answer, "analysis_id": aid,
                })
                assert r_sum.status_code == 503
                assert req_body["mode"] == "fallback"
                assert learn_body["provider"] == "rules"
                assert fb_body["provider"] == "rules"
                results["stages"]["malformed_response"] = {
                    "summary_suggestion": {"status": r_sum.status_code, "detail": sum_body.get("detail"), "ms": ms_sum},
                    "requirements": {"status": r_req.status_code, "body": req_body, "ms": ms_req},
                    "learning": {"status": r_learn.status_code, "provider": learn_body.get("provider"), "ms": ms_learn},
                    "interview_feedback": {"status": r_fb.status_code, "provider": fb_body.get("provider"), "ms": ms_fb},
                }
            finally:
                fake_malformed.shutdown()
                fake_malformed.server_close()

            # 5. Provider timeout (loopback fixture sleeps past the 8s attempt read timeout)
            reset_budget()
            fake_sleep, base_sleep = _fake_server("sleep")
            try:
                _clear_ai_env()
                os.environ.update(LLM_BASE_URL=base_sleep, LLM_MODEL="qwen2.5:1.5b")
                r_req, req_body, ms_req = call(client, "POST", "/api/ai/requirements", json={"clauses": clauses})
                r_learn, learn_body, ms_learn = call(client, "POST", "/api/ai/learning", json={"analysis_id": aid, "revision": 0})
                assert req_body["mode"] == "fallback"
                assert learn_body["provider"] == "rules"
                results["stages"]["provider_timeout"] = {
                    "requirements": {"status": r_req.status_code, "body": req_body, "ms": ms_req},
                    "learning": {"status": r_learn.status_code, "provider": learn_body.get("provider"), "ms": ms_learn},
                }
            finally:
                fake_sleep.shutdown()
                fake_sleep.server_close()

            # 6. Cross-user isolation (learning, feedback, and summary suggestion do not leak)
            _clear_ai_env()
            assert client.post("/api/logout").is_success
            assert client.post("/api/auth/register", json={
                "email": "phase15d2-second@example.invalid", "password": password,
            }).is_success
            r_learn, learn_body, ms_learn = call(client, "POST", "/api/ai/learning", json={"analysis_id": aid, "revision": 0})
            r_fb, fb_body, ms_fb = call(client, "POST", "/api/interview/feedback", json={
                "role": "software-engineer", "question": question, "answer": answer, "analysis_id": aid,
            })
            r_req, req_body, ms_req = call(client, "POST", "/api/ai/requirements", json={"clauses": ["Python"]})
            r_sum, sum_body, ms_sum = call(client, "POST", "/api/profile/summary-suggestion", json={"sections": sections})
            assert r_learn.status_code == 404 and r_fb.status_code == 404
            assert r_req.status_code == 200 and req_body["mode"] == "offline"
            assert r_sum.status_code == 503
            master_second = client.get("/api/workspace").json()["profile"]
            assert not master_second.get("raw") and not master_second.get("sections")
            results["stages"]["isolation_and_offline_second_user"] = {
                "learning": {"status": r_learn.status_code, "detail": learn_body.get("detail"), "ms": ms_learn},
                "interview_feedback": {"status": r_fb.status_code, "detail": fb_body.get("detail"), "ms": ms_fb},
                "requirements": {"status": r_req.status_code, "body": req_body, "ms": ms_req},
                "summary_suggestion": {"status": r_sum.status_code, "detail": sum_body.get("detail"), "ms": ms_sum},
                "second_user_master_empty": not master_second.get("raw") and not master_second.get("sections"),
            }
    finally:
        _clear_ai_env()
        try:
            if "db" in locals():
                db.engine.dispose()
        except Exception:
            pass
        tmp.cleanup()

    OUT.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(results, indent=2, ensure_ascii=False))
    print("PASS: Phase 15D.2 API verification written to", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
