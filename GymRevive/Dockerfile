FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
COPY gymrevive.part01 /tmp/gymrevive.part01
COPY gymrevive.part02 /tmp/gymrevive.part02
COPY gymrevive.part03 /tmp/gymrevive.part03
COPY gymrevive.part04 /tmp/gymrevive.part04
COPY gymrevive.part05 /tmp/gymrevive.part05

RUN cat /tmp/gymrevive.part01 /tmp/gymrevive.part02 /tmp/gymrevive.part03 /tmp/gymrevive.part04 /tmp/gymrevive.part05 > /tmp/gymrevive-prod.tar.xz && \
    python - <<'PY'
import tarfile
with tarfile.open('/tmp/gymrevive-prod.tar.xz', 'r:xz') as archive:
    archive.extractall('/app', filter='data')
PY

RUN python -m pip install --upgrade pip && \
    python -m pip install -r requirements.txt

EXPOSE 10000
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-10000} --proxy-headers"]
