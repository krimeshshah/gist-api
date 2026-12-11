
# syntax=docker/dockerfile:1.7

# =====================================================
# Stage 1: Builder
# =====================================================
FROM python:3.12-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /build


# Copy dependency definition
COPY requirements.txt .

# Install dependencies using BuildKit pip cache
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --upgrade pip && \
    pip install --no-compile --prefix=/install -r requirements.txt


# =====================================================
# Stage 2: Runtime
# =====================================================
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Copy virtual environment from builder
COPY --from=builder /install /usr/local

# Copy application source code
COPY app ./app

# Application port
EXPOSE 8080

# Run as non-root user
USER nobody

# Start FastAPI application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]
