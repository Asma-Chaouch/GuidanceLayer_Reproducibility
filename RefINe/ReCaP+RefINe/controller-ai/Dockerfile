FROM python:3.11-slim
WORKDIR /app
COPY controller_ai.py .
COPY models/ /app/models/
RUN pip install flask kubernetes pandas joblib scikit-learn==1.6.1
ENV model_path=/app/models/random_forest_model.joblib
CMD ["python", "controller_ai.py"]
