# Deployment Guide

This guide covers different deployment options for the NB-Whisper Transcription API.

## Railway Deployment (Recommended for Production)

Railway is a modern platform that makes deployment extremely simple.

### Prerequisites
- A [GitHub](https://github.com) account
- A [Railway](https://railway.app) account (free tier available)

### Step 1: Push to GitHub

```bash
# If not already initialized
git init
git add .
git commit -m "Initial commit"

# Create a new repository on GitHub, then:
git remote add origin https://github.com/yourusername/whisper-server.git
git branch -M main
git push -u origin main
```

### Step 2: Deploy to Railway

#### Option A: Using Railway Dashboard (Easiest)

1. Go to [Railway Dashboard](https://railway.app/dashboard)
2. Click **"New Project"**
3. Select **"Deploy from GitHub repo"**
4. Choose your `whisper-server` repository
5. Railway will automatically:
   - Detect the `Dockerfile`
   - Build the Docker image
   - Deploy the container
   - Assign a public URL

#### Option B: Using Railway CLI

```bash
# Install Railway CLI
npm i -g @railway/cli

# Login
railway login

# Link to a new project
railway init

# Deploy
railway up

# Get the public URL
railway domain
```

### Step 3: Test Your Deployment

```bash
# Replace with your Railway URL
export API_URL="https://your-app.railway.app"

# Test health
curl $API_URL/health

# Test transcription (with an audio file)
curl -X POST "$API_URL/transcribe" \
  -F "file=@your-audio.mp3" \
  -F "language=no"
```

### Railway Configuration

Railway automatically handles:
- ✅ Port assignment (via `PORT` environment variable)
- ✅ HTTPS/SSL certificates
- ✅ Health checks
- ✅ Automatic restarts on failure
- ✅ Zero-downtime deployments

### Scaling Considerations

The free tier on Railway includes:
- 500 hours of execution time per month
- 512MB RAM
- Shared CPU

For production workloads:
- **Upgrade to Railway Pro** for more resources
- Consider using **smaller models** (base, small) for faster CPU transcription
- Implement **request queuing** for high traffic
- Use **GPU instances** for better performance

## Local Development

### Using Docker Compose (Recommended)

```bash
# Build and run
docker-compose up --build

# Run in background
docker-compose up -d

# View logs
docker-compose logs -f

# Stop
docker-compose down
```

### Using Python Directly

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run server
python main.py

# Or use uvicorn directly
uvicorn main:app --reload
```

## Docker Hub Deployment

If you want to push to Docker Hub for use elsewhere:

```bash
# Build and tag
docker build -t yourusername/whisper-server:latest .

# Login to Docker Hub
docker login

# Push
docker push yourusername/whisper-server:latest

# Run anywhere
docker run -p 8000:8000 yourusername/whisper-server:latest
```

## Other Cloud Platforms

### Google Cloud Run

```bash
# Install gcloud CLI
# https://cloud.google.com/sdk/docs/install

# Build and push to Google Container Registry
gcloud builds submit --tag gcr.io/YOUR_PROJECT_ID/whisper-server

# Deploy to Cloud Run
gcloud run deploy whisper-server \
  --image gcr.io/YOUR_PROJECT_ID/whisper-server \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --memory 2Gi \
  --cpu 2 \
  --timeout 300
```

### AWS Elastic Container Service (ECS)

```bash
# Push to ECR
aws ecr create-repository --repository-name whisper-server
docker tag whisper-server:latest AWS_ACCOUNT_ID.dkr.ecr.REGION.amazonaws.com/whisper-server:latest
aws ecr get-login-password | docker login --username AWS --password-stdin AWS_ACCOUNT_ID.dkr.ecr.REGION.amazonaws.com
docker push AWS_ACCOUNT_ID.dkr.ecr.REGION.amazonaws.com/whisper-server:latest

# Then create ECS task and service via AWS Console
```

### Azure Container Instances

```bash
# Create resource group
az group create --name whisper-rg --location eastus

# Deploy container
az container create \
  --resource-group whisper-rg \
  --name whisper-server \
  --image whisper-server:latest \
  --dns-name-label whisper-unique-name \
  --ports 8000 \
  --cpu 2 \
  --memory 4
```

## Environment Variables

The application supports these environment variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `PORT` | `8000` | Server port (Railway sets this automatically) |
| `LOG_LEVEL` | `INFO` | Logging level (DEBUG, INFO, WARNING, ERROR) |

## Monitoring and Logs

### Railway Logs

```bash
# Using Railway CLI
railway logs

# Or view in Railway Dashboard
```

### Health Check

The API provides a `/health` endpoint for monitoring:

```bash
curl https://your-app.railway.app/health
```

Expected response:
```json
{"status": "healthy"}
```

## Performance Optimization

### For CPU Deployment

1. **Use smaller models for faster transcription:**
   - `NbAiLab/nb-whisper-tiny` - Fastest, ~39M parameters
   - `NbAiLab/nb-whisper-base` - Fast, ~74M parameters
   - `NbAiLab/nb-whisper-small` - Balanced, ~244M parameters
   - `NbAiLab/nb-whisper-medium` - Accurate, ~769M parameters
   - `NbAiLab/nb-whisper-large` - Most accurate, ~1550M parameters

2. **Change model in `main.py`:**
   ```python
   asr_pipeline = pipeline(
       task="automatic-speech-recognition",
       model="NbAiLab/nb-whisper-small",  # Change here
       device=-1
   )
   ```

### For GPU Deployment

1. **Change device in `main.py`:**
   ```python
   asr_pipeline = pipeline(
       task="automatic-speech-recognition",
       model="NbAiLab/nb-whisper-large",
       device=0  # Use first GPU
   )
   ```

2. **Update Dockerfile to use CUDA base image:**
   ```dockerfile
   FROM nvidia/cuda:11.8.0-base-ubuntu22.04
   # ... rest of Dockerfile
   ```

## Troubleshooting

### Model Takes Too Long to Load

**Problem:** First request takes 30-60 seconds

**Solutions:**
1. Use a smaller model (tiny, base, or small)
2. Add model warmup on startup (see main.py)
3. Use faster-whisper library for better CPU performance

### Out of Memory Errors

**Problem:** Container crashes with OOM

**Solutions:**
1. Use a smaller model
2. Increase memory allocation in Railway/cloud provider
3. Process audio in smaller chunks

### Railway Build Fails

**Problem:** Docker build times out

**Solutions:**
1. Check Railway build logs
2. Ensure Dockerfile is valid
3. Optimize Docker layers
4. Contact Railway support

## Security Considerations

1. **Rate Limiting:** Add rate limiting for production (e.g., using slowapi)
2. **Authentication:** Add API key authentication if needed
3. **File Size Limits:** Configure max upload size in FastAPI
4. **CORS:** Enable CORS if accessed from web browsers

Example with rate limiting:
```python
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@app.post("/transcribe")
@limiter.limit("10/minute")
async def transcribe(...):
    ...
```

## Cost Estimates

### Railway Pricing (as of 2024)

- **Free Tier:** $5 of usage per month
- **Pro Plan:** $20/month + usage
- **Hobby Plan:** $5/month + usage

Typical costs for this application:
- Idle time: ~$0.002/hour
- Active processing: ~$0.02/hour
- Average: ~$10-30/month depending on usage

### Optimization Tips

1. Use Railway's sleep feature to shut down during inactivity
2. Use smaller models to reduce processing time
3. Implement caching for repeated transcriptions
4. Consider batch processing for multiple files

## Support

For issues specific to:
- **This API:** Open an issue on GitHub
- **NB-Whisper model:** Contact ailab@nb.no or check [model card](https://huggingface.co/NbAiLab/nb-whisper-large)
- **Railway:** Check [Railway docs](https://docs.railway.app/) or [Discord](https://discord.gg/railway)

