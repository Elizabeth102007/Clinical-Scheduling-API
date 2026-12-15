
# syntax=docker/dockerfile:1


FROM python:3.12-slim AS builder

WORKDIR /build

# Create an isolated environment for application dependencies
RUN python -m venv /opt/venv

# Ensure installations go into the virtual environment
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements.txt .

# Install dependencies using BuildKit's pip cache
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install -r requirements.txt && \
    rm -rf \
        /opt/venv/lib/python3.12/site-packages/pip \
        /opt/venv/lib/python3.12/site-packages/pip-*.dist-info \
        /opt/venv/bin/pip \
        /opt/venv/bin/pip3 \
        /opt/venv/bin/pip3.12



FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH"

WORKDIR /app

# Create a non-root user
RUN addgroup --system appgroup && \
    adduser --system --ingroup appgroup appuser

# Copy only the prepared virtual environment
COPY --from=builder /opt/venv /opt/venv

# Copy application source
COPY --chown=appuser:appgroup . .

USER appuser

EXPOSE 8080

CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8080}"]