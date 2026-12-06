# Build from the repository root (see compose.override.yaml).
FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    TESSERACT_CMD=/usr/bin/tesseract \
    STORAGE_DIR=/data/uploads \
    ML_MODEL_PATH=/opt/factuscan/models/field-confidence-v1.joblib \
    OMP_THREAD_LIMIT=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        tesseract-ocr tesseract-ocr-fra tesseract-ocr-eng libglib2.0-0 libgomp1 \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 10001 factuscan \
    && useradd --uid 10001 --gid factuscan --create-home factuscan \
    && mkdir -p /data/uploads \
    && chown -R factuscan:factuscan /data

WORKDIR /opt/factuscan/backend
COPY factu-scan-saas-backend/requirements.txt ./requirements.txt
RUN python -m pip install --requirement requirements.txt

COPY factu-scan-saas-backend/alembic.ini ./alembic.ini
COPY factu-scan-saas-backend/alembic ./alembic
COPY factu-scan-saas-backend/app ./app
COPY factu-scan-saas-backend/scripts/cleanup_ui_account.py ./scripts/cleanup_ui_account.py
COPY scripts/check-docker.py ./check_docker.py
COPY storage/models/field-confidence-v1.joblib storage/models/field-confidence-v1.json /opt/factuscan/models/

USER factuscan
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
