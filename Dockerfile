# ── Stage 1: build dependencies ──────────────────────────────────────────────
FROM python:3.12-slim AS builder

WORKDIR /app

# Install deps into a prefix so they can be copied cleanly
COPY requirements.txt .
RUN pip install --prefix=/install --no-cache-dir -r requirements.txt


# ── Stage 2: runtime image ───────────────────────────────────────────────────
FROM python:3.12-slim

# Create a non-root user and group
RUN groupadd --gid 1001 appgroup && \
    useradd --uid 1001 --gid 1001 --no-create-home --shell /sbin/nologin appuser

WORKDIR /app

# Copy installed packages from builder
COPY --from=builder /install /usr/local

# Copy application source
COPY app.py .
COPY models.py .
COPY static/  static/
COPY templates/ templates/
COPY data/      data/

# The data directory needs to be writable (YAML files are updated at runtime)
RUN chown -R appuser:appgroup /app

# Switch to non-root user
USER appuser

EXPOSE 5400

# Use Werkzeug dev server (debug=False in container)
ENV FLASK_ENV=production \
    PYTHONUNBUFFERED=1

CMD ["python", "app.py"]
