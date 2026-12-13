# KelepEye Core imajı. Derleme bağlamı depo kökü olmalı (karar motoru da kopyalanır):
#   docker build -f core/Dockerfile -t kelepeye-core .
# İç ağda çalışır; dışarıya port yayınlanmaz, yalnızca backend erişir.
FROM python:3.12-slim

WORKDIR /app
COPY decision-engine /app/decision-engine
COPY core /app/core
RUN pip install --no-cache-dir /app/decision-engine /app/core \
 && useradd --system --create-home core \
 && mkdir -p /data && chown core /data

USER core
ENV KELEPEYE_CORE_DB=/data/core.db \
    KELEPEYE_NARRATOR=template \
    PYTHONUNBUFFERED=1
VOLUME ["/data"]
EXPOSE 8790
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8790/health', timeout=4)"
CMD ["uvicorn", "kelepeye_core.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8790"]
