FROM python:3.13-slim
WORKDIR /service
COPY docker/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
USER 65534:65534
EXPOSE 8035
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8035"]
