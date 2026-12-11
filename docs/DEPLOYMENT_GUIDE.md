# Running and deployment

On the existing Windows checkout, launch **Start Placement Pilot.cmd**. It builds the client and serves it together with FastAPI on 127.0.0.1 port 8010. Stop the process with Ctrl+C. Use the fresh-install commands and optional environment variables in the README.

For a manual start, run npm.cmd run build followed by .\.venv\Scripts\python.exe -m uvicorn backend.serve:app --host 127.0.0.1 --port 8010. Verify /api/health. The default SQLite database is placement-local.db. Back it up while the app is stopped. The app starts without AI or licensed-job credentials.

The GitHub Actions workflow defines dependency installation, a production build and backend regression suites, including the labelled evaluation. The equivalent commands ran locally. Hosted CI, PostgreSQL deployment, public TLS and reverse proxy configuration have not been exercised in this checkout.

A multi-stage `Dockerfile` and an `app` service in `compose.yaml` are provided for a container run with PostgreSQL. Build the image with `docker build -t placementpilot .`, or start both services with `docker compose up --build`. The image exposes port 8010 and checks `/api/health`. The Docker path was added but not verified in this environment; confirm it before relying on it.
