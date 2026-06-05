FROM python:3.11-slim

WORKDIR /app

COPY ../webhook_configuration/certs /certs

COPY Refine/Refine.py .

COPY Refine/models/ /app/models/

RUN pip install --no-cache-dir flask requests kubernetes joblib pandas scikit-learn==1.6.1

ENV model_path=/app/models/random_forest_model.joblib


CMD ["python", "Refine.py"]
