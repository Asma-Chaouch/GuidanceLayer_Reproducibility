FROM python:3.11-slim
WORKDIR /app
COPY ../webhook_configuration/certs /certs
COPY Strategy_4_AD/AD.py .
RUN pip install flask requests
CMD ["python", "AD.py"]
