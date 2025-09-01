FROM python:3.11-slim

# System dependencies (OCR + PDF)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl poppler-utils ghostscript tesseract-ocr && \
    apt-get clean && rm -rf /var/lib/apt/lists/*

# Upgrade pip
RUN pip install --no-cache-dir --upgrade pip

# Install Python deps
RUN pip install \
  docling==2.45.0 \
  docling-core==2.45.0 \
  fastapi uvicorn pydantic python-multipart transformers minio

WORKDIR /app
COPY app.py /app/app.py

EXPOSE 8080

# no autoreload in container (use for dev only locally)
CMD ["uvicorn", "app:api", "--host", "0.0.0.0", "--port", "8080", "--log-level", "debug"]


