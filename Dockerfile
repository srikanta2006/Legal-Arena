FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOME=/home/arena \
    CHROMADB_DIR=/opt/legal/index MOOT_DB=/state/moot.sqlite3 \
    OBSERVABILITY_DB=/state/observability.sqlite3 PORT=8000
WORKDIR /opt/legal/backend
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && pip check && \
    useradd -m -u 10001 arena && mkdir /state /opt/legal/index && chown arena /state /opt/legal/index
COPY backend/app ./app
COPY data /opt/legal/data
USER arena
RUN LLM_PROVIDER=ollama python -m app.deploy --seed
ENV ENVIRONMENT=production
EXPOSE 8000
CMD ["sh", "-c", "exec python -m uvicorn app.main:app --host 0.0.0.0 --port \"$PORT\" --workers 1 --no-access-log --no-proxy-headers --timeout-graceful-shutdown 30"]
