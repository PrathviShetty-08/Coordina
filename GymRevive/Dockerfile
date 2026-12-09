FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
COPY gymrevive-source.tar.xz /tmp/gymrevive-source.tar.xz
RUN python - <<'PY'
import tarfile
with tarfile.open('/tmp/gymrevive-source.tar.xz', 'r:xz') as archive:
    archive.extractall('/app', filter='data')
PY
WORKDIR /app/GymRevive
RUN python -m pip install --upgrade pip && \
    python -m pip install -r requirements.txt

EXPOSE 10000
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-10000} --proxy-headers"]
