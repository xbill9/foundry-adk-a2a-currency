# Benchmark ADK A2A agent for Cloud Run. Build from within adk_agent/.
FROM python:3.13-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY pyproject.toml uv.lock agent.py ./

RUN uv sync --frozen

# Cloud Run injects PORT; MCP_SERVER_URL and GOOGLE_API_KEY must be provided
# at deploy time (use Secret Manager for the key, not an env literal).
EXPOSE 8080

CMD ["/bin/sh", "-c", "/app/.venv/bin/uvicorn agent:a2a_app --host 0.0.0.0 --port ${PORT:-8080}"]
