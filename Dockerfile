FROM python:3.11-slim

# Node.js 20+ is a runtime dependency: the Azure DevOps MCP server is launched through npx.
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl ca-certificates \
    && curl -fsSL https://deb.nodesource.com/setup_20.x | bash - \
    && apt-get install -y --no-install-recommends nodejs \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY spec_generator ./spec_generator
COPY wsgi.py .

RUN useradd --create-home appuser \
    && mkdir -p generated_specs \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"

# One process (one MCP subprocess); threads give request concurrency.
CMD ["gunicorn", "--bind=0.0.0.0:8000", "--worker-class=gthread", "--threads=4", "--timeout=600", "wsgi:app"]
