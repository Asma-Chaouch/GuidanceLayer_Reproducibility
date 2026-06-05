FROM python:3.11-slim

WORKDIR /app

COPY ../webhook_configuration/certs /certs

COPY ReCaP+RefINe/webhook.py .


RUN pip install flask requests

CMD ["python", "webhook.py"]

