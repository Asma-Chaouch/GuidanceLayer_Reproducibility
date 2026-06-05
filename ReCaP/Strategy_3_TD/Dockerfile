FROM python:3.11-slim
WORKDIR /app
COPY ../webhook_configuration/certs /certs
COPY Strategy_3_TD/TD.py .
RUN pip install flask requests
CMD ["python", "TD.py"]
