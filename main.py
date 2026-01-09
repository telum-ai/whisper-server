"""
Minimal FastAPI server for Norwegian Whisper transcription.
Accepts audio files and returns transcribed text.
"""
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse
from transformers import pipeline
import tempfile
import os
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="NB-Whisper Transcription API",
    description="API for transcribing Norwegian audio using NB-Whisper-Large model",
    version="1.0.0"
)

# Initialize the ASR pipeline (lazy loading on first request)
asr_pipeline = None


def get_asr_pipeline():
    """Lazy load the ASR pipeline to avoid loading model on startup."""
    global asr_pipeline
    if asr_pipeline is None:
        logger.info("Loading NB-Whisper-Large model...")
        asr_pipeline = pipeline(
            task="automatic-speech-recognition",
            model="NbAiLab/nb-whisper-large",
            device=-1  # Force CPU
        )
        logger.info("Model loaded successfully")
    return asr_pipeline


@app.get("/")
async def root():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "model": "NbAiLab/nb-whisper-large",
        "device": "cpu"
    }


@app.get("/health")
async def health():
    """Health check endpoint for Railway."""
    return {"status": "healthy"}


@app.post("/transcribe")
async def transcribe(
    file: UploadFile = File(...),
    language: str = "no",
    task: str = "transcribe"
):
    """
    Transcribe an audio file.
    
    Args:
        file: Audio file (mp3, wav, m4a, etc.)
        language: Language code (default: 'no' for Norwegian, can be 'nn' for Nynorsk, 'en' for English)
        task: Task type (default: 'transcribe')
    
    Returns:
        JSON with transcribed text
    """
    if not file:
        raise HTTPException(status_code=400, detail="No file provided")
    
    # Save uploaded file to temporary location
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1]) as tmp_file:
            content = await file.read()
            tmp_file.write(content)
            tmp_file_path = tmp_file.name
        
        logger.info(f"Processing file: {file.filename} ({len(content)} bytes)")
        
        # Get the ASR pipeline
        asr = get_asr_pipeline()
        
        # Transcribe with recommended settings
        result = asr(
            tmp_file_path,
            chunk_length_s=28,  # Recommended by NB-Whisper docs
            generate_kwargs={
                'task': task,
                'language': language
            }
        )
        
        logger.info(f"Transcription completed for {file.filename}")
        
        return JSONResponse(content={
            "text": result["text"],
            "language": language,
            "task": task
        })
    
    except Exception as e:
        logger.error(f"Error processing file: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error processing audio: {str(e)}")
    
    finally:
        # Clean up temporary file
        if 'tmp_file_path' in locals():
            try:
                os.unlink(tmp_file_path)
            except Exception as e:
                logger.warning(f"Failed to delete temporary file: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app=app, host="0.0.0.0", port=8000)

