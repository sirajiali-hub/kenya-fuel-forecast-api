# Recipe for the container: a small Linux with Python, your code, your data, and the web service.
FROM python:3.13-slim

# Do not write .pyc files; show logs straight away
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

WORKDIR /app

# Install packages first, so Docker reuses this layer when only the code changes
COPY requirements-api.txt .
RUN pip install --no-cache-dir -r requirements-api.txt

# Code and data
COPY fuel_model/ fuel_model/
COPY api/ api/
COPY data/ data/

# Work out the forecast now, while building, so the service starts in a second
RUN python -m api.precompute

# Run as a normal user, not root (safer)
RUN useradd --create-home appuser
USER appuser

# Cloud Run tells the container which port to use through PORT; 8080 when run locally
ENV PORT=8080
EXPOSE 8080

# Docker checks /health every 30 seconds; the first check waits 60 seconds for the forecast to compute
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
  CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ[\"PORT\"]}/health', timeout=4)"

CMD ["sh", "-c", "uvicorn api.main:app --host 0.0.0.0 --port ${PORT}"]
