FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
COPY gymrevive.part01 /tmp/gymrevive.part01
COPY gymrevive.part02 /tmp/gymrevive.part02
COPY gymrevive.part03 /tmp/gymrevive.part03
COPY gymrevive.part04 /tmp/gymrevive.part04
COPY gymrevive.part05a /tmp/gymrevive.part05a
COPY gymrevive.part05b1 /tmp/gymrevive.part05b1
COPY gymrevive.part05b2 /tmp/gymrevive.part05b2
COPY gymrevive.part05b3a /tmp/gymrevive.part05b3a
COPY gymrevive.part05b3b /tmp/gymrevive.part05b3b
COPY gymrevive.part05b3c /tmp/gymrevive.part05b3c
COPY gymrevive.part05b4 /tmp/gymrevive.part05b4

RUN cat \
    /tmp/gymrevive.part01 \
    /tmp/gymrevive.part02 \
    /tmp/gymrevive.part03 \
    /tmp/gymrevive.part04 \
    /tmp/gymrevive.part05a \
    /tmp/gymrevive.part05b1 \
    /tmp/gymrevive.part05b2 \
    /tmp/gymrevive.part05b3a \
    /tmp/gymrevive.part05b3b \
    /tmp/gymrevive.part05b3c \
    /tmp/gymrevive.part05b4 > /tmp/gymrevive-prod.tar.xz && \
    python - <<'PY'
import tarfile
with tarfile.open('/tmp/gymrevive-prod.tar.xz', 'r:xz') as archive:
    archive.extractall('/app', filter='data')
PY

RUN python -m pip install --upgrade pip && \
    python -m pip install -r requirements.txt

EXPOSE 10000
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-10000} --proxy-headers"]
