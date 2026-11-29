# GPU image for Cloud Run. Models are baked in so a cold start does not download them.
FROM ollama/ollama:latest

RUN apt-get update && apt-get install -y --no-install-recommends python3 python3-venv curl \
    && rm -rf /var/lib/apt/lists/*
RUN python3 -m venv /venv && /venv/bin/pip install --no-cache-dir \
    fastapi==0.115.6 "uvicorn[standard]==0.34.0" httpx==0.28.1 faster-whisper==1.1.1 av==19.0.2 \
    requests nvidia-cublas-cu12 "nvidia-cudnn-cu12==9.*"

ENV OLLAMA_MODELS=/models/ollama OLLAMA_KEEP_ALIVE=-1 OLLAMA_HOST=127.0.0.1:11434 \
    WHISPER_DIR=/models/whisper PYTHONUNBUFFERED=1

RUN /venv/bin/python -c "from faster_whisper import download_model; \
    download_model('large-v3-turbo', output_dir='/models/whisper')"
RUN (ollama serve > /tmp/ollama.log 2>&1 &) && sleep 5 && ollama pull qwen2.5vl:7b

WORKDIR /srv
COPY main.py audio.py prompts.py start.sh ./
ENTRYPOINT []
CMD ["sh", "/srv/start.sh"]
