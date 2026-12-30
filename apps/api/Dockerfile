# Construir desde la raíz del repo:
#   docker build -f apps/api/Dockerfile -t worlds-pet-api .
FROM ghcr.io/astral-sh/uv:0.13.7 AS uv
FROM python:3.13-slim

COPY --from=uv /uv /uvx /bin/

WORKDIR /repo/apps/api
COPY apps/api/pyproject.toml apps/api/uv.lock apps/api/.python-version ./
RUN uv sync --frozen --no-dev
COPY apps/api/manage.py ./
COPY apps/api/config ./config
COPY apps/api/worldpet ./worldpet
COPY apps/api/accounts ./accounts

RUN useradd --create-home appuser && chown -R appuser:appuser /repo
USER appuser
ENV PATH="/repo/apps/api/.venv/bin:$PATH"
EXPOSE 3000
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:3000", "--workers", "2"]
