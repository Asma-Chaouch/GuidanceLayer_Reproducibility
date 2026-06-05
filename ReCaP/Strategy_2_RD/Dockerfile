FROM python:3.11-slim
WORKDIR /app
COPY ../webhook_configuration/certs /certs
COPY Strategy_2_RD/RD.py .
RUN pip install flask requests
CMD ["python", "RD.py"]
