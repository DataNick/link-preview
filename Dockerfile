# download ready-made file system (Debian Linux)
FROM python:3.14-slim
# bring in the uv binary
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/   

WORKDIR /app

COPY pyproject.toml uv.lock ./
# deps only, cached layer. installs packages
# RUN happens once at build time
# CMD happens every time a container starts
RUN uv sync --frozen --no-dev --no-install-project      

COPY README.md ./
COPY src/ ./src/
# install your project
RUN uv sync --frozen --no-dev                           

ENV PATH="/app/.venv/bin:$PATH"
EXPOSE 8000
CMD ["uvicorn", "link_preview_api.main:app", "--app-dir", "src", "--host", "0.0.0.0", "--port", "8000"]