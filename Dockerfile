# VNPT AI - Track 2 The Builder
# Docker Image for Multi-Model Pipeline

# Base image - Python 3.10 slim (no GPU needed for API-based LLM)
FROM python:3.10-slim

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# Set working directory
WORKDIR /code

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt /code/requirements.txt

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY predict.py /code/predict.py
COPY inference.sh /code/inference.sh

# Make inference script executable
RUN chmod +x /code/inference.sh

# Create data directory (for local testing)
RUN mkdir -p /code/data

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import requests; print('OK')" || exit 1

# Default command - run inference script
CMD ["/bin/bash", "/code/inference.sh"]
