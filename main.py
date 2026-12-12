"""FastAPI web UI and authenticated API for private speech production."""
import asyncio
import hmac
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Literal, Annotated

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool
from starlette.staticfiles import StaticFiles
import engine

ROOT = Path(__file__).resolve().parent
API_KEY = os.getenv("SPEECH_API_KEY", "")
MAX_BYTES = int(os.getenv("MAX_UPLOAD_MB", "50")) * 1024 * 1024
MAX_SECONDS = int(os.getenv("MAX_AUDIO_SECONDS", "900"))
# One inference job at a time to protect a small CPU-only VM.
job_lock = asyncio.Lock()

app = FastAPI(title="Speech Studio", version="0.4.0")
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")

@app.middleware("http")
async def guard(request, call_next):
    if request.url.path.startswith("/api/") and request.url.path != "/api/health":
        if API_KEY and not hmac.compare_digest(
            request.headers.get("x-api-key", "").encode(), API_KEY.encode()
        ):
            return JSONResponse({"detail": "Invalid API key"}, status_code=401)
        # Require known length for uploads to bound parsing before FastAPI.
        if request.method == "POST":
            value = request.headers.get("content-length")
            if value is None:
                return JSONResponse({"detail": "Content-Length required"}, status_code=411)
            try:
                length = int(value)
            except ValueError:
                return JSONResponse({"detail": "Invalid Content-Length"}, status_code=400)
            limit = MAX_BYTES + 64 * 1024 if request.url.path == "/api/transcribe" else 64 * 1024
            if length < 0 or length > limit:
                return JSONResponse({"detail": "Request too large"}, status_code=413)
    return await call_next(request)

class TTSRequest(BaseModel):
    text: str = Field(min_length=1, max_length=5000)
    voice: str = Field(default="af_heart", min_length=1, max_length=40)
    speed: float = Field(default=1.0, ge=0.5, le=2.0)

@app.get("/", include_in_schema=False)
async def index():
    return FileResponse(ROOT / "static" / "index.html")

@app.get("/api/health")
async def health():
    return {"status": "ok", "model": engine.WHISPER_MODEL, "busy": job_lock.locked(),
            "tts_engine": "kokoro-onnx-int8", "stt_engine": "whisper.cpp", "models_present": engine.available(), "auth_required": bool(API_KEY), "max_upload_mb": MAX_BYTES // 1024**2,
            "max_audio_seconds": MAX_SECONDS}

@app.get("/api/voices")
async def voices():
    return [{"id": k, "language": v[0], "label": v[1]} for k, v in engine.VOICES.items()]

async def inference(func, *args):
    if job_lock.locked():
        raise HTTPException(429, "Server busy. Try again shortly.")
    async with job_lock:
        try:
            return await run_in_threadpool(func, *args)
        except HTTPException:
            raise
        except Exception as exc:
            # Never expose local paths or dependency error text to remote clients.
            import logging
            logging.getLogger(__name__).exception("Inference failed")
            raise HTTPException(503, "Speech engine unavailable. Check server logs and models.") from exc

@app.post("/api/tts", responses={200: {"content": {"audio/wav": {}}}})
async def tts(body: TTSRequest):
    if not body.text.strip():
        raise HTTPException(422, "Text is empty.")
    if body.voice not in engine.VOICES:
        raise HTTPException(422, "Unknown Kokoro voice.")
    wav = await inference(engine.speak, body.text.strip(), body.voice, body.speed)
    return Response(wav, media_type="audio/wav", headers={
        "Content-Disposition": 'attachment; filename="speech.wav"',
        "Cache-Control": "no-store",
    })

def normalize_audio(source, target, max_seconds=MAX_SECONDS):
    # Disable network protocols for uploaded media; cap decoded duration and probe time.
    cmd = ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error",
           "-protocol_whitelist", "file,pipe", "-format_whitelist", "wav,mp3,mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,ogg,flac,aac", "-i", str(source), "-vn", "-t", str(max_seconds + 1),
           "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", "-y", str(target)]
    try:
        subprocess.run(cmd, check=True, timeout=120, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        raise HTTPException(422, "Cannot decode audio/video.") from exc
    import wave
    with wave.open(str(target), "rb") as audio:
        if audio.getnframes() / audio.getframerate() > max_seconds:
            raise HTTPException(413, f"Audio exceeds {max_seconds} seconds.")
        if not audio.getnframes():
            raise HTTPException(422, "No audio samples found.")

def decode_and_transcribe(src, wav, language):
    normalize_audio(src, wav)
    return engine.transcribe(wav, language)

@app.post("/api/transcribe")
async def transcription(
    file: Annotated[UploadFile, File()],
    language: Annotated[Literal["auto", "id", "en"], Form()] = "auto",
    output: Annotated[Literal["json", "txt", "srt", "vtt"], Form()] = "json",
):
    try:
        with tempfile.TemporaryDirectory(prefix="speech-") as temp:
            src, wav = Path(temp) / "upload", Path(temp) / "audio.wav"
            total = 0
            with src.open("wb") as f:
                while chunk := await file.read(1024 * 1024):
                    total += len(chunk)
                    if total > MAX_BYTES:
                        raise HTTPException(413, "File too large.")
                    f.write(chunk)
            if not total:
                raise HTTPException(422, "Empty file.")
            result = await inference(decode_and_transcribe, src, wav, language)
            if output == "json":
                return JSONResponse(result, headers={"Cache-Control": "no-store"})
            data = result["text"] if output == "txt" else engine.subtitles(result["segments"], output)
            media = "text/vtt" if output == "vtt" else "text/plain"
            return Response(data, media_type=media, headers={
                "Content-Disposition": f'attachment; filename="transcript.{output}"',
                "Cache-Control": "no-store",
            })
    finally:
        await file.close()

