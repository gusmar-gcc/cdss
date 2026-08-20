# Multi-stage secure Dockerfile for Google ADK CDSS Application
FROM python:3.11-slim AS builder

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# Final Runtime Image
FROM python:3.11-slim AS runner

WORKDIR /app

# Create unprivileged user for security compliance (Least Privilege)
RUN useradd -u 1001 -m cdssuser

COPY --from=builder /root/.local /home/cdssuser/.local
COPY --chown=cdssuser:cdssuser . .

ENV PATH=/home/cdssuser/.local/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    PORT=8080

USER cdssuser

EXPOSE 8080

CMD ["uvicorn", "web.app:app", "--host", "0.0.0.0", "--port", "8080"]
