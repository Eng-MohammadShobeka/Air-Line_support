FROM python:3.12-slim
WORKDIR /srv
COPY requirements.txt requirements-ocr.txt ./
ARG INSTALL_OCR=false
RUN if [ "$INSTALL_OCR" = "true" ]; then pip install --no-cache-dir -r requirements-ocr.txt; else pip install --no-cache-dir -r requirements.txt; fi
COPY . .
