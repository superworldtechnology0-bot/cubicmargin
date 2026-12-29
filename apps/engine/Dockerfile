FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 CM_SCRATCH=/var/lib/cm/scratch HOME=/var/lib/cm
WORKDIR /srv
RUN --mount=type=bind,source=.,target=/source --mount=type=secret,id=ca \
    if [ -f /run/secrets/ca ]; then export PIP_CERT=/run/secrets/ca; fi && \
    pip install --no-cache-dir --no-compile -r /source/backend/requirements.txt && \
    useradd -u 10001 -m -d /var/lib/cm cm && install -d -m 0700 -o cm -g cm /var/lib/cm/scratch && \
    mkdir apps && cp -r /source/scripts /source/backend /source/alembic.ini . && cp -r /source/apps/engine /source/apps/__init__.py apps/ && chmod -R a+rX /srv
USER cm
EXPOSE 8123
CMD ["uvicorn","apps.engine.main:app","--host","0.0.0.0","--port","8123","--no-access-log"]
