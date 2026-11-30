# ---- Stage 1: build the React frontend ------------------------------------
FROM node:26-slim AS frontend
WORKDIR /src/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# ---- Stage 2: FastAPI backend with Tesseract OCR --------------------------
FROM python:3.13-slim

# OCR languages: German and English by default. Add more packages here
# (e.g. tesseract-ocr-fra) and set SORTIFY_OCR_LANG to match.
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      tesseract-ocr tesseract-ocr-deu tesseract-ocr-eng \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

RUN useradd -m -u 1000 appuser \
 && mkdir -p /data \
 && chown appuser:appuser /data
# Code stays owned by root: the app user can read it but not change it.
COPY backend/app backend/app
COPY --from=frontend /src/frontend/dist frontend/dist

USER appuser
WORKDIR /app/backend
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    SORTIFY_DATA_DIR=/data
VOLUME ["/data"]
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=3).status == 200 else 1)" || exit 1
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
