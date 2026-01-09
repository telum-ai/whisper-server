"""
Simple test script for the Whisper API.
"""
import requests
import sys

def test_health(base_url: str = "http://localhost:8000"):
    """Test the health endpoint."""
    print(f"Testing health endpoint at {base_url}...")
    response = requests.get(f"{base_url}/health")
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}")
    return response.status_code == 200

def test_transcribe(audio_file: str, base_url: str = "http://localhost:8000", language: str = "no"):
    """Test the transcribe endpoint."""
    print(f"\nTesting transcribe endpoint with {audio_file}...")
    
    with open(audio_file, "rb") as f:
        files = {"file": (audio_file, f, "audio/mpeg")}
        data = {"language": language}
        response = requests.post(f"{base_url}/transcribe", files=files, data=data)
    
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        result = response.json()
        print(f"Transcription: {result['text']}")
        print(f"Language: {result['language']}")
    else:
        print(f"Error: {response.text}")
    
    return response.status_code == 200

if __name__ == "__main__":
    base_url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
    
    # Test health
    if test_health(base_url=base_url):
        print("✓ Health check passed")
    else:
        print("✗ Health check failed")
        sys.exit(1)
    
    # Test transcription if audio file provided
    if len(sys.argv) > 2:
        audio_file = sys.argv[2]
        language = sys.argv[3] if len(sys.argv) > 3 else "no"
        if test_transcribe(audio_file=audio_file, base_url=base_url, language=language):
            print("\n✓ Transcription test passed")
        else:
            print("\n✗ Transcription test failed")
            sys.exit(1)
    else:
        print("\nSkipping transcription test (no audio file provided)")
        print("Usage: python test_api.py [base_url] [audio_file] [language]")

