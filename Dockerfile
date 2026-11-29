FROM python:3.11-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY web/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY web/app ./app
COPY web/static ./static
COPY web/samples ./samples
RUN useradd --create-home kadam
USER kadam
EXPOSE 8080
# Uvicorn would print http://0.0.0.0:8080, which a browser cannot open, so say this instead.
CMD ["sh", "-c", "echo \"Ek Kadam is ready: open http://localhost:${PORT:-8080} in Chrome\" && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8080} --log-level warning"]
