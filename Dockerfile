# Deterministic cross-OS render container for content-gen (macOS / Linux / Windows Docker)
# Pin base image & Chromium via Playwright so PNG renders stay pixel-consistent everywhere.
FROM python:3.12.9-slim-bookworm

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PLAYWRIGHT_BROWSERS_PATH=/ms-playwright

RUN apt-get update && apt-get install -y --no-install-recommends \
      ca-certificates \
      fontconfig \
      libnss3 libatk1.0-0 libatk-bridge2.0-0 libcups2 libdrm2 \
      libxkbcommon0 libxcomposite1 libxdamage1 libxfixes3 libxrandr2 \
      libgbm1 libasound2 libpango-1.0-0 libcairo2 \
    && pip install --no-cache-dir playwright==1.51.0 \
    && playwright install chromium \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace
CMD ["python3", "scripts/validate_system.py"]
