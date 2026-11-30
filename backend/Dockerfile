FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    espeak-ng \
    espeak-ng-data \
    libespeak-ng1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY tests ./tests
ENV JANVOICE_HOST=0.0.0.0
ENV JANVOICE_PORT=8000
ENV JANVOICE_WHISPER_MODEL_DIR=/app/models/faster-whisper-small
ENV JANVOICE_TTS_MODELS_DIR=/app/models/tts
ENV JANVOICE_DATABASE_PATH=/app/data/janvoice.db

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
