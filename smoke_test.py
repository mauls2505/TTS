"""Real model smoke test, running through the FastAPI endpoints."""
import io
import wave
import time
from fastapi.testclient import TestClient
import main

headers = {"x-api-key": main.API_KEY}
with TestClient(main.app) as client:
    print("Testing real Kokoro TTS...", flush=True)
    t = time.monotonic()
    response = client.post("/api/tts", json={"text": "Hello! This is a test of the speech studio. The weather is beautiful today.", "voice": "af_heart"}, headers=headers)
    assert response.status_code == 200, response.text
    audio = response.content
    with wave.open(io.BytesIO(audio), "rb") as wav:
        assert wav.getframerate() == 24000 and wav.getnchannels() == 1 and wav.getnframes() > 24000
        print(f"WAV: {wav.getnframes()/24000:.2f}s, generated in {time.monotonic()-t:.2f}s", flush=True)
    for language in ("en", "auto"):
        print(f"Testing native whisper.cpp ({language})...", flush=True)
        t = time.monotonic()
        response = client.post("/api/transcribe", headers=headers, files={"file": ("test.wav", audio, "audio/wav")}, data={"language": language})
        assert response.status_code == 200, response.text
        result = response.json()
        print(result, flush=True)
        assert result["language"] == "en" and result["segments"]
        assert "weather" in result["text"].lower() and "speech" in result["text"].lower(), result
        print(f"Transcription took {time.monotonic()-t:.2f}s", flush=True)
print("Real model smoke test passed.", flush=True)
