FROM python:3.13-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py *.json ./
COPY static ./static
RUN install -d -o 65534 -g 65534 /donnees
USER 65534
# keep-alive : plus long que celui de Caddy (2 min), sinon Caddy reutilise parfois une connexion juste fermee (erreur 502)
CMD ["uvicorn","serveur:app","--host","0.0.0.0","--port","8000","--no-access-log","--timeout-keep-alive","130","--timeout-graceful-shutdown","3"]
