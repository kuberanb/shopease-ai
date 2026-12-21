# Build with: docker build -t shopease-api .
FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.13.13 /uv /usr/local/bin/uv

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_NO_CACHE=1 \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app

# Packages change less often than code, so they are installed first and reused.
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project

COPY migrations migrations
COPY scripts scripts
COPY src src

# Run as a normal user, who can write only to the media folder.
RUN useradd --uid 1000 --no-create-home app && install -d -o app -g app media
USER app
VOLUME /app/media

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s \
    CMD ["python", "-c", "from urllib.request import urlopen; urlopen('http://127.0.0.1:8000/health/live', timeout=3)"]
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
