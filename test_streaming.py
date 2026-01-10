"""
Test client for the streaming transcription WebSocket endpoint.
"""
import asyncio
import websockets
import wave
import sys
import json
import librosa
import numpy as np


async def stream_audio_file(audio_file: str, base_url: str = "ws://localhost:8000", language: str = "no"):
    """
    Stream an audio file to the transcription WebSocket endpoint.
    
    Args:
        audio_file: Path to audio file (mp3, wav, etc.)
        base_url: Base WebSocket URL
        language: Language code for transcription
    """
    # Connect to WebSocket
    ws_url = f"{base_url}/transcribe-stream?language={language}&task=transcribe"
    print(f"Connecting to {ws_url}...")
    
    async with websockets.connect(ws_url) as websocket:
        print(f"Connected! Streaming {audio_file}...")
        
        # Load audio file and resample to 16kHz mono
        print("Loading audio file...")
        audio, sr = librosa.load(audio_file, sr=16000, mono=True)
        print(f"Loaded {len(audio)} samples ({len(audio)/16000:.2f} seconds)")
        
        # Convert to int16 for streaming
        audio_int16 = (audio * 32768).astype(np.int16)
        audio_bytes = audio_int16.tobytes()
        
        # Stream in chunks (simulate real-time streaming)
        chunk_size = 16000 * 2  # 2 seconds of audio (2 bytes per sample)
        total_chunks = len(audio_bytes) // chunk_size + (1 if len(audio_bytes) % chunk_size else 0)
        
        print(f"Streaming {total_chunks} chunks...")
        
        # Start a task to receive messages
        async def receive_messages():
            try:
                while True:
                    message = await websocket.recv()
                    data = json.loads(message)
                    
                    if "text" in data:
                        print(f"\n📝 [{data['start']:.1f}s - {data['end']:.1f}s]: {data['text']}")
                        if data.get('is_final'):
                            print("✓ [FINAL]")
                    elif "status" in data:
                        print(f"\nStatus: {data['status']}")
                        if data['status'] == 'completed':
                            break
                    elif "error" in data:
                        print(f"\n❌ Error: {data['error']}")
                        break
            except websockets.exceptions.ConnectionClosed:
                print("\n⚠️  Connection closed")
        
        # Start receiver task
        receiver_task = asyncio.create_task(receive_messages())
        
        # Send audio chunks
        for i in range(0, len(audio_bytes), chunk_size):
            chunk = audio_bytes[i:i + chunk_size]
            await websocket.send(chunk)
            print(f"Sent chunk {i//chunk_size + 1}/{total_chunks} ({len(chunk)} bytes)", end='\r')
            
            # Simulate real-time by adding delay
            # (in real scenario, chunks would arrive as they're recorded)
            await asyncio.sleep(0.5)  # Smaller delay for faster testing
        
        print(f"\n✓ Finished sending {len(audio_bytes)} bytes")
        
        # Send END signal
        print("Sending END signal...")
        await websocket.send("END")
        
        # Wait for final results
        await receiver_task
        
        print("\n✓ Transcription completed!")


async def stream_microphone(base_url: str = "ws://localhost:8000", language: str = "no", duration: int = 10):
    """
    Stream audio from microphone to the transcription WebSocket endpoint.
    
    Args:
        base_url: Base WebSocket URL
        language: Language code for transcription
        duration: Recording duration in seconds
    
    Note: Requires pyaudio to be installed
    """
    try:
        import pyaudio
    except ImportError:
        print("❌ pyaudio not installed. Install with: pip install pyaudio")
        return
    
    # Connect to WebSocket
    ws_url = f"{base_url}/transcribe-stream?language={language}&task=transcribe"
    print(f"Connecting to {ws_url}...")
    
    async with websockets.connect(ws_url) as websocket:
        print(f"Connected! Recording for {duration} seconds...")
        
        # Audio parameters
        CHUNK = 8000  # 0.5 seconds of audio
        FORMAT = pyaudio.paInt16
        CHANNELS = 1
        RATE = 16000
        
        # Initialize PyAudio
        p = pyaudio.PyAudio()
        stream = p.open(
            format=FORMAT,
            channels=CHANNELS,
            rate=RATE,
            input=True,
            frames_per_buffer=CHUNK
        )
        
        print("🎤 Recording... (speak now)")
        
        # Start receiver task
        async def receive_messages():
            try:
                while True:
                    message = await websocket.recv()
                    data = json.loads(message)
                    
                    if "text" in data:
                        print(f"\n📝 {data['text']}")
                    elif "status" in data and data['status'] == 'completed':
                        break
            except websockets.exceptions.ConnectionClosed:
                pass
        
        receiver_task = asyncio.create_task(receive_messages())
        
        # Record and stream
        frames_to_record = int(RATE / CHUNK * duration)
        for i in range(frames_to_record):
            data = stream.read(CHUNK, exception_on_overflow=False)
            await websocket.send(data)
            print(f"Recording... {i+1}/{frames_to_record}", end='\r')
        
        print("\n✓ Recording finished")
        
        # Cleanup
        stream.stop_stream()
        stream.close()
        p.terminate()
        
        # Send END signal
        await websocket.send("END")
        
        # Wait for final results
        await receiver_task
        
        print("\n✓ Transcription completed!")


def main():
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python test_streaming.py <audio_file> [base_url] [language]")
        print("  python test_streaming.py --mic [base_url] [language] [duration]")
        print("\nExamples:")
        print("  python test_streaming.py audio.mp3")
        print("  python test_streaming.py audio.wav ws://localhost:8000 no")
        print("  python test_streaming.py --mic ws://localhost:8000 no 10")
        sys.exit(1)
    
    if sys.argv[1] == "--mic":
        base_url = sys.argv[2] if len(sys.argv) > 2 else "ws://localhost:8000"
        language = sys.argv[3] if len(sys.argv) > 3 else "no"
        duration = int(sys.argv[4]) if len(sys.argv) > 4 else 10
        asyncio.run(stream_microphone(base_url=base_url, language=language, duration=duration))
    else:
        audio_file = sys.argv[1]
        base_url = sys.argv[2] if len(sys.argv) > 2 else "ws://localhost:8000"
        language = sys.argv[3] if len(sys.argv) > 3 else "no"
        asyncio.run(stream_audio_file(audio_file=audio_file, base_url=base_url, language=language))


if __name__ == "__main__":
    main()

