FROM python:3.11-slim
WORKDIR /app
COPY controller_node.py .
RUN pip install flask kubernetes pandas
CMD ["python", "controller_node.py"]
