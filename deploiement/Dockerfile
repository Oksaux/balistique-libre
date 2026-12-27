FROM python:3.13-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY moteur.py calcul.py repartition.py plan_pdf.py demo.py retours.py schema_pdf.py vol.py carnet.py amorces.py langue.py comptes.py serveur.py modele.json poing.json balles.json etuis.json ./
COPY static ./static
RUN install -d -o 65534 -g 65534 /donnees
USER 65534
CMD ["uvicorn","serveur:app","--host","0.0.0.0","--port","8000","--no-access-log"]
