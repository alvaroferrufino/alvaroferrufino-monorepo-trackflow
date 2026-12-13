FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app

RUN pip install --no-cache-dir uv

# Preserve monorepo package paths: main.py imports services.api.* and packages.incident_analyzer.*.
COPY services/api/requirements.txt /app/services/api/requirements.txt
RUN uv pip install --system -r /app/services/api/requirements.txt
COPY services/api /app/services/api
COPY packages /app/packages
RUN mkdir -p /app/services/api/data
ENV TRACKFLOW_AUTH_DB=/app/services/api/data/auth.json \
    TRACKFLOW_PASSWORD_RESET_DB=/app/services/api/data/password_reset.json \
    TRACKFLOW_SUPPLIERS_DB=/app/services/api/data/suppliers.json
VOLUME ["/app/services/api/data"]

EXPOSE 8000
CMD ["uvicorn", "services.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
