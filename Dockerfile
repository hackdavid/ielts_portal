FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.8 /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PYTHONUNBUFFERED=1 PATH="/app/.venv/bin:$PATH"
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --extra postgres --extra server --no-install-project
COPY . .
RUN useradd --create-home app && mkdir -p media staticfiles && chown -R app media staticfiles
USER app
EXPOSE 8000
CMD ["python", "scripts/start_server.py"]
