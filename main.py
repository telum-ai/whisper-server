"""
Minimal FastAPI server for Norwegian Whisper transcription.
Accepts audio files and returns transcribed text.
Supports both batch and streaming transcription.
"""
from fastapi import FastAPI, File, UploadFile, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
from transformers import pipeline
import tempfile
import os
import logging
import json
from streaming import AudioStreamProcessor

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="NB-Whisper Transcription API",
    description="""
    API for transcribing Norwegian audio using NB-Whisper-Large model.
    
    ## Endpoints
    
    ### Batch Transcription
    - **POST /transcribe** - Upload an audio file and get complete transcription
    
    ### Real-time Streaming (WebSocket)
    - **WS /transcribe-stream** - Stream audio and receive real-time transcription
      - Connect to: `ws://your-host/transcribe-stream?language=no&task=transcribe`
      - Send: Raw audio bytes (16-bit PCM, mono, 16kHz)
      - Receive: JSON messages with incremental transcription results
      - End: Send text message "END" to signal completion
      - See /docs/streaming for detailed documentation
    """,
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


@app.get("/", tags=["Health"])
async def root():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "model": "NbAiLab/nb-whisper-large",
        "device": "cpu"
    }


@app.get("/health", tags=["Health"])
async def health():
    """Health check endpoint for Railway."""
    return {"status": "healthy"}


@app.get("/docs/streaming", tags=["Documentation"])
async def streaming_docs():
    """
    Documentation for the WebSocket streaming endpoint.
    
    ## WebSocket Endpoint: /transcribe-stream
    
    ### Connection
    Connect to: `ws://your-host/transcribe-stream?language=no&task=transcribe`
    
    ### Query Parameters
    - `language` (optional): Language code - `no` (Bokmål, default), `nn` (Nynorsk), or `en` (English)
    - `task` (optional): Task type - `transcribe` (default)
    
    ### Protocol
    1. Client connects via WebSocket
    2. Client sends raw audio bytes (16-bit PCM, mono, 16kHz sampling rate)
    3. Server processes audio in 3-second chunks
    4. Server sends JSON messages with transcription results
    5. Client sends text message "END" when finished
    6. Server sends final results and completion message
    
    ### Message Format (Server → Client)
    ```json
    {
        "text": "transcribed text segment",
        "start": 0.0,
        "end": 3.0,
        "is_final": false
    }
    ```
    
    ### Example using Python
    ```python
    import asyncio
    import websockets
    import json
    
    async def stream_audio():
        uri = "ws://localhost:8000/transcribe-stream?language=no"
        async with websockets.connect(uri) as websocket:
            # Send audio chunks (16-bit PCM, 16kHz mono)
            for chunk in audio_chunks:
                await websocket.send(chunk)
                response = await websocket.recv()
                data = json.loads(response)
                print(f"{data['text']}")
            
            # Signal end
            await websocket.send("END")
    ```
    
    ### Example using JavaScript
    ```javascript
    const ws = new WebSocket('ws://localhost:8000/transcribe-stream?language=no');
    
    ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        console.log(`[${data.start}s - ${data.end}s]: ${data.text}`);
    };
    
    // Send audio chunks
    mediaRecorder.ondataavailable = (event) => {
        ws.send(event.data);
    };
    
    // When done
    ws.send("END");
    ```
    
    ### Test Client
    Use the provided test client:
    ```bash
    python test_streaming.py audio.mp3
    ```
    """
    return {
        "endpoint": "/transcribe-stream",
        "protocol": "WebSocket",
        "audio_format": {
            "encoding": "16-bit PCM",
            "channels": 1,
            "sample_rate": 16000
        },
        "query_parameters": {
            "language": {
                "type": "string",
                "default": "no",
                "options": ["no", "nn", "en"]
            },
            "task": {
                "type": "string",
                "default": "transcribe",
                "options": ["transcribe"]
            }
        },
        "response_format": {
            "text": "string - transcribed text segment",
            "start": "float - start time in seconds",
            "end": "float - end time in seconds",
            "is_final": "boolean - whether this is the final segment"
        },
        "control_messages": {
            "end_of_stream": "Send text message 'END' to signal completion"
        },
        "example_urls": {
            "local": "ws://localhost:8000/transcribe-stream?language=no",
            "production": "ws://your-domain.com/transcribe-stream?language=no"
        }
    }


@app.post("/transcribe", tags=["Transcription"])
async def transcribe(
    file: UploadFile = File(...),
    language: str = "no",
    task: str = "transcribe"
):
    """
    Transcribe an audio file (batch processing).
    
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


@app.websocket("/transcribe-stream")
async def transcribe_stream(websocket: WebSocket):
    """
    WebSocket endpoint for streaming transcription.
    
    Protocol:
        Client sends: Raw audio bytes (16-bit PCM, mono, 16kHz)
        Server sends: JSON messages with transcription results
        
    Message format:
        {
            "text": "transcribed text segment",
            "start": 0.0,
            "end": 2.5,
            "is_final": false
        }
    
    To finish: Client sends text message "END" to signal end of audio stream
    """
    await websocket.accept()
    logger.info(f"WebSocket connection established: {websocket.client}")
    
    # Get optional parameters from query string
    language = websocket.query_params.get("language", "no")
    task = websocket.query_params.get("task", "transcribe")
    
    # Get the ASR pipeline
    asr = get_asr_pipeline()
    
    # Create stream processor
    processor = AudioStreamProcessor(
        asr_pipeline=asr,
        language=language,
        task=task,
        chunk_length_s=30.0,
        min_chunk_length_s=3.0  # Process every 3 seconds
    )
    
    try:
        logger.info(f"Starting streaming transcription: language={language}, task={task}")
        
        while True:
            # Receive data from client
            data = await websocket.receive()
            
            # Check if it's a text message (control message)
            if "text" in data:
                message = data["text"]
                logger.info(f"Received control message: {message}")
                
                if message == "END":
                    # Process remaining audio
                    final_result = processor.finish()
                    if final_result:
                        await websocket.send_json(final_result)
                    
                    # Send completion message
                    await websocket.send_json({
                        "status": "completed",
                        "message": "Transcription completed"
                    })
                    break
            
            # Check if it's binary audio data
            elif "bytes" in data:
                audio_bytes = data["bytes"]
                logger.debug(f"Received {len(audio_bytes)} bytes of audio")
                
                # Add to processor buffer
                processor.add_audio_chunk(audio_bytes)
                
                # Process if enough audio accumulated
                result = processor.process_chunk()
                
                if result:
                    logger.info(f"Transcription: {result['text']}")
                    await websocket.send_json(result)
            
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected: {websocket.client}")
    except Exception as e:
        logger.error(f"Error in streaming transcription: {e}", exc_info=True)
        try:
            await websocket.send_json({
                "error": str(e),
                "status": "error"
            })
        except:
            pass
    finally:
        try:
            await websocket.close()
        except:
            pass
        logger.info("WebSocket connection closed")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app=app, host="0.0.0.0", port=8000)

