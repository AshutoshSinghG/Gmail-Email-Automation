FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY config.py .
COPY src/ ./src/

# Create directories for mounted volumes
RUN mkdir -p credentials data logs

CMD ["python", "src/main.py"]
