FROM python:3.12-slim AS base

RUN groupadd -r healthclaw && useradd -r -g healthclaw -s /bin/false healthclaw

WORKDIR /app

COPY api/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY api/src/ ./src/

RUN chown -R healthclaw:healthclaw /app
USER healthclaw

EXPOSE 8000

CMD ["uvicorn", "src.gateway.app:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
