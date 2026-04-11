# =============================================================================
# Stage 1: deps — install all Python dependencies into a virtual environment
# =============================================================================
FROM python:3.12-slim AS deps

WORKDIR /app

# System packages needed to compile psycopg2, cryptography, Pillow
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install uv for fast dependency installation
RUN pip install --no-cache-dir uv==0.4.18

COPY pyproject.toml ./

# Create venv and install prod dependencies only
RUN uv venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
RUN uv pip install --no-cache -e ".[prod]"


# =============================================================================
# Stage 2: production — slim image, no build tools
# =============================================================================
FROM python:3.12-slim AS production

WORKDIR /app

# Runtime system packages only
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy venv from deps stage
COPY --from=deps /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy application source
COPY src/ ./src/
COPY alembic/ ./alembic/
COPY alembic.ini ./

# Non-root user for security
RUN addgroup --system appgroup && adduser --system --ingroup appgroup appuser
USER appuser

# FastAPI runs on 8000
EXPOSE 8000

# PYTHONPATH so `from shared_kernel` and `from modules.X` resolve correctly
ENV PYTHONPATH="/app/src"

# Health check — hits the /health endpoint every 30s
HEALTHCHECK --interval=30s --timeout=10s --start-period=20s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
