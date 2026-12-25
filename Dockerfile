# syntax=docker/dockerfile:1
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Install Python requirements (core runtime + dashboard/pipeline plotting deps)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    "streamlit>=1.30.0" "plotly>=5.18.0" "matplotlib>=3.7.0"

# Copy application files
COPY . .

# Expose API and Streamlit ports
EXPOSE 8000 8501

# Container health probe
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)" || exit 1

# Default command starts FastAPI microservice
CMD ["uvicorn", "api:app", "--host", "0.0.0.0", "--port", "8000"]
