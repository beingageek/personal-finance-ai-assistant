# ============================================================
# Finance Assistant — MCP Server
# Python 3.12 slim base with Tesseract OCR and Poppler
# for PDF text extraction and scanned document fallback
# ============================================================

# ─────────────────────────────────────────────
# Stage 1: Builder
# Install Python dependencies in an isolated layer
# so the final image only copies compiled wheels
# ─────────────────────────────────────────────
FROM python:3.12-slim AS builder

WORKDIR /build

# Install build tools needed to compile some Python packages
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    libffi-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy and install Python dependencies into a local prefix
# Using --prefix keeps them separate from system Python
COPY requirements.txt .
RUN pip install --upgrade pip \
    && pip install --prefix=/install --no-cache-dir -r requirements.txt


# ─────────────────────────────────────────────
# Stage 2: Runtime
# Lean final image — only what's needed to run
# ─────────────────────────────────────────────
FROM python:3.12-slim AS runtime

# ── System dependencies ───────────────────────────────────────
# tesseract-ocr     : OCR engine for scanned PDFs
# poppler-utils     : provides pdfinfo / pdftoppm used by pdf2image
# libgomp1          : required by some numpy/pdfplumber internals
# curl              : used by Docker healthcheck
RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr \
    tesseract-ocr-eng \
    poppler-utils \
    libgomp1 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# ── Copy installed Python packages from builder ───────────────
COPY --from=builder /install /usr/local

# ── Create non-root user for security ────────────────────────
RUN groupadd --gid 1001 mcpuser \
    && useradd --uid 1001 --gid mcpuser --shell /bin/bash --create-home mcpuser

# ── Application directory ─────────────────────────────────────
WORKDIR /app

# Copy application source code
COPY . .

# ── Data volume mount points ──────────────────────────────────
# These directories are expected to be mounted from the host
# via Docker Compose bind mounts. Creating them here ensures
# they exist with correct ownership if mounts are absent.
RUN mkdir -p /data/statements /data/database /data/exports \
    && chown -R mcpuser:mcpuser /app /data

# Switch to non-root user
USER mcpuser

# ── Environment defaults ──────────────────────────────────────
# These can all be overridden via docker-compose.yml or .env
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app \
    MCP_PORT=8080 \
    SQLITE_DB_PATH=/data/database/finance.db \
    PDF_INPUT_DIR=/data/statements \
    LLM_BASE_URL=http://finance-llama-cpp:8080/v1 \
    LLM_MODEL=Ministral-3-3B-Instruct-2512-Q4_K_M \
    LLM_EXTRACTION_MODEL=Ministral-3-3B-Instruct-2512-Q4_K_M \
    LOG_LEVEL=INFO

# ── Expose MCP server port ────────────────────────────────────
EXPOSE 8080

# ── Healthcheck ───────────────────────────────────────────────
# Hits the /health endpoint that main.py should expose
# Gives the server 15s to start before first check
HEALTHCHECK --interval=30s --timeout=10s --start-period=15s --retries=3 \
    CMD curl -f http://localhost:${MCP_PORT}/health || exit 1

# ── Entrypoint ────────────────────────────────────────────────
CMD ["python", "main.py"]
