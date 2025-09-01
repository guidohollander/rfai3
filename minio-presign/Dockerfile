FROM python:3.11-slim
WORKDIR /app
RUN pip install fastapi uvicorn boto3
COPY presign ./presign
CMD ["uvicorn", "presign.app:app", "--host", "0.0.0.0", "--port", "8088"]
