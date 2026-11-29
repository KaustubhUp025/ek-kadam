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
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8080}"]
