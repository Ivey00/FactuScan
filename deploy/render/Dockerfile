# One free Render web service; the build context must be the repository root.
FROM node:24-bookworm-slim AS node-base
FROM node-base AS ui
WORKDIR /ui
COPY factu-scan-saas-frontend/package.json factu-scan-saas-frontend/package-lock.json ./
RUN npm ci
COPY factu-scan-saas-frontend/ ./
ENV NEXT_TELEMETRY_DISABLED=1 \
    NEXT_PUBLIC_API_URL=/api/v1 \
    INTERNAL_API_URL=http://127.0.0.1:8000
# Git does not preserve an empty public directory; the runtime COPY needs it.
RUN mkdir -p public && npm run build

FROM python:3.12-slim-bookworm AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 \
    NEXT_TELEMETRY_DISABLED=1 NODE_ENV=production \
    OMP_THREAD_LIMIT=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
    TESSERACT_CMD=/usr/bin/tesseract \
    STORAGE_BACKEND=database PROCESSING_MODE=embedded \
    ML_CONFIDENCE_ENABLED=false COOKIE_SECURE=true EMAIL_TRANSPORT=disabled \
    DATABASE_STORAGE_LIMIT_MB=500 OCR_MAX_PIXELS=4000000 MAX_IMAGE_PIXELS=4000000 OCR_TIMEOUT_SECONDS=120 \
    NODE_OPTIONS=--max-old-space-size=192 PORT=10000
RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr tesseract-ocr-fra tesseract-ocr-eng libglib2.0-0 libgomp1 libstdc++6 \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 10001 factuscan \
    && useradd --uid 10001 --gid factuscan --create-home factuscan
COPY --from=node-base /usr/local/bin/node /usr/local/bin/node
WORKDIR /opt/factuscan/backend
COPY factu-scan-saas-backend/requirements.txt ./requirements.txt
COPY deploy/render/filter_requirements.py /tmp/filter_requirements.py
RUN python /tmp/filter_requirements.py requirements.txt /tmp/requirements-free.txt \
    && python -m pip install -r /tmp/requirements-free.txt \
    && rm /tmp/filter_requirements.py /tmp/requirements-free.txt
COPY factu-scan-saas-backend/alembic.ini ./alembic.ini
COPY factu-scan-saas-backend/alembic ./alembic
COPY factu-scan-saas-backend/app ./app
COPY --from=ui --chown=factuscan:factuscan /ui/.next/standalone /opt/factuscan/frontend
COPY --from=ui --chown=factuscan:factuscan /ui/.next/static /opt/factuscan/frontend/.next/static
COPY --from=ui --chown=factuscan:factuscan /ui/public /opt/factuscan/frontend/public
COPY deploy/render/start.py /opt/factuscan/start.py
USER factuscan
EXPOSE 10000
CMD ["python", "/opt/factuscan/start.py"]
