FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ ./src/
COPY config.yaml .

EXPOSE 8000 9108

CMD ["python", "src/netpulse.py", "server"]