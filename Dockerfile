# Multi-stage build: compile the React client, then serve it with FastAPI.
FROM node:24-alpine AS client
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY index.html tsconfig.json vite.config.js ./
COPY public ./public
COPY src ./src
RUN npm run build

FROM python:3.14-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt requirements.lock.txt ./
RUN pip install --no-cache-dir -r requirements.lock.txt
COPY backend ./backend
COPY --from=client /app/dist ./dist
RUN useradd --create-home --shell /bin/sh appuser && chown -R appuser:appuser /app
USER appuser
EXPOSE 8010
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8010/api/health', timeout=3)"
CMD ["python", "-m", "uvicorn", "backend.serve:app", "--host", "0.0.0.0", "--port", "8010"]
