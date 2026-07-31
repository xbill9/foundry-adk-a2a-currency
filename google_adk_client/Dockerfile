FROM python:3.13-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/
ENV PYTHONUNBUFFERED=1
WORKDIR /app

COPY pyproject.toml uv.lock agent.py ./
RUN uv sync --frozen

EXPOSE 8080
CMD ["/app/.venv/bin/adk", "api_server", "--host", "0.0.0.0", "--port", "8080", "/app"]
