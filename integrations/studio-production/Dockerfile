FROM python:3.12-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg fonts-dejavu-core && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY integrations/studio-production/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY src /app/src
COPY tools /app/tools
COPY site /app/site
COPY config /app/config
COPY proposals /app/proposals
RUN useradd --uid 10001 --create-home studio && mkdir /data && chown studio:studio /data
USER studio
EXPOSE 8765
VOLUME ["/data"]
CMD ["python", "-u", "src/studio_production_server.py", "--host", "0.0.0.0", "--port", "8765", "--state", "/data", "--catalog", "/sources/catalog.json"]
