#!/bin/bash

# VNPT AI - Track 2 The Builder
# Inference Script - End-to-End Pipeline

echo "=========================================="
echo "VNPT AI Hackathon - Track 2 The Builder"
echo "Multi-Model Pipeline Inference"
echo "=========================================="

# Set working directory
cd /code

# Check if private_test.json exists
if [ ! -f "/code/private_test.json" ]; then
    echo "[ERROR] private_test.json not found at /code/private_test.json"
    exit 1
fi

echo "[INFO] Found private_test.json"

# Check if api-keys.json exists
if [ ! -f "/code/api-keys.json" ]; then
    echo "[ERROR] api-keys.json not found at /code/api-keys.json"
    exit 1
fi

echo "[INFO] Found api-keys.json"

# Run the main prediction pipeline
echo "[INFO] Starting prediction pipeline..."
python /code/predict.py

# Check if output files were created
if [ -f "/code/submission.csv" ] && [ -f "/code/submission_time.csv" ]; then
    echo "[SUCCESS] Pipeline completed successfully!"
    echo "[INFO] Generated files:"
    echo "  - submission.csv"
    echo "  - submission_time.csv"
    
    # Show first few lines of output
    echo ""
    echo "=== Preview of submission.csv ==="
    head -5 /code/submission.csv
    
    echo ""
    echo "=== Preview of submission_time.csv ==="
    head -5 /code/submission_time.csv
else
    echo "[ERROR] Output files were not generated!"
    exit 1
fi

echo ""
echo "=========================================="
echo "Inference completed!"
echo "=========================================="
