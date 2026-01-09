#!/bin/bash

# Quick start script for NB-Whisper Transcription API

set -e

echo "🚀 NB-Whisper Transcription API - Quick Start"
echo "=============================================="
echo ""

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    echo "   Visit: https://docs.docker.com/get-docker/"
    exit 1
fi

echo "✓ Docker is installed"
echo ""

# Build the Docker image
echo "📦 Building Docker image..."
docker build -t whisper-server .
echo "✓ Docker image built successfully"
echo ""

# Run the container
echo "🏃 Starting container..."
docker run -d -p 8000:8000 --name whisper-server whisper-server
echo "✓ Container started successfully"
echo ""

# Wait for the server to be ready
echo "⏳ Waiting for server to be ready..."
for i in {1..30}; do
    if curl -s http://localhost:8000/health > /dev/null 2>&1; then
        echo "✓ Server is ready!"
        break
    fi
    if [ $i -eq 30 ]; then
        echo "❌ Server did not start in time"
        echo "   Check logs with: docker logs whisper-server"
        exit 1
    fi
    sleep 2
done
echo ""

# Display information
echo "✅ NB-Whisper API is running!"
echo ""
echo "📍 API URL: http://localhost:8000"
echo "📖 API Docs: http://localhost:8000/docs"
echo "💚 Health Check: http://localhost:8000/health"
echo ""
echo "📝 Test transcription:"
echo "   curl -X POST http://localhost:8000/transcribe \\"
echo "     -F \"file=@your-audio.mp3\" \\"
echo "     -F \"language=no\""
echo ""
echo "🛑 To stop: docker stop whisper-server"
echo "🗑️  To remove: docker rm whisper-server"
echo ""

