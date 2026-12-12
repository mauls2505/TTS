"""Local lightweight CPU inference: Kokoro ONNX INT8 and native whisper.cpp."""
import io
import atexit
import os
import wave
import gc
from pathlib import Path
from functools import lru_cache
import numpy as np

ROOT = Path(os.environ.get("MODEL_DIR", "models"))
WHISPER_MODEL = "base-q5_1"
CPU_THREADS = max(1,min(4,int(os.getenv("CPU_THREADS", "2"))))
VOICE_GROUPS = {
    "af": ("en-us", "US female", "heart alloy aoede bella jessica kore nicole nova river sarah sky"),
    "am": ("en-us", "US male", "adam echo eric fenrir liam michael onyx puck santa"),
    "bf": ("en-gb", "UK female", "alice emma isabella lily"),
    "bm": ("en-gb", "UK male", "daniel fable george lewis"),
}
VOICES = {f"{k}_{name}": (lang, f"{name.title()} · {label}") for k,(lang,label,names) in VOICE_GROUPS.items() for name in names.split()}
ASSET_NAMES=("kokoro-v1.0.int8.onnx","voices-v1.0.bin","ggml-base-q5_1.bin")

def available():
    return all((ROOT / name).is_file() for name in ASSET_NAMES)

@lru_cache(maxsize=1)
def get_kokoro():
    from kokoro_onnx import Kokoro
    import onnxruntime as ort
    options=ort.SessionOptions()
    options.intra_op_num_threads=CPU_THREADS
    options.inter_op_num_threads=1
    session=ort.InferenceSession(str(ROOT / ASSET_NAMES[0]),sess_options=options,providers=["CPUExecutionProvider"])
    model=Kokoro.from_session(session,str(ROOT / ASSET_NAMES[1]))
    return model

@lru_cache(maxsize=1)
def get_whisper():
    from pywhispercpp.model import Model
    path=ROOT / ASSET_NAMES[2]
    if not path.is_file():
        raise FileNotFoundError("Whisper GGML model missing")
    return Model(str(path), context_params={"use_gpu":False}, n_threads=CPU_THREADS,
                 print_progress=False, print_realtime=False, no_context=True)

@atexit.register
def release_models():
    get_whisper.cache_clear()
    get_kokoro.cache_clear()
    gc.collect()

def speak(text, voice, speed):
    # Unload the other engine before loading this one.
    get_whisper.cache_clear()
    gc.collect()
    if voice not in VOICES:
        raise ValueError("Unknown Kokoro voice")
    lang,_=VOICES[voice]
    samples, rate=get_kokoro().create(text,voice=voice,speed=speed,lang=lang)
    arr=np.asarray(samples,dtype=np.float32).reshape(-1)
    if not arr.size or not np.isfinite(arr).all():
        raise ValueError("No valid audio produced")
    pcm=(np.clip(arr,-1,1)*32767).astype("<i2")
    out=io.BytesIO()
    with wave.open(out,"wb") as w:
        w.setparams((1,2,int(rate),0,"NONE","not compressed"))
        w.writeframes(pcm.tobytes())
    return out.getvalue()

def transcribe(path,language):
    get_kokoro.cache_clear()
    gc.collect()
    with wave.open(str(path),"rb") as wav:
        if (wav.getframerate(),wav.getnchannels(),wav.getsampwidth())!=(16000,1,2):
            raise ValueError("Expected mono 16kHz PCM16")
        samples=np.frombuffer(wav.readframes(wav.getnframes()),dtype="<i2").astype(np.float32)/32768.0
    duration=len(samples)/16000
    if not samples.size or float(np.max(np.abs(samples))) < 0.0001:
        return {"language":language,"duration":round(duration,3),"text":"","segments":[]}
    model=get_whisper()
    detected=language
    if language=="auto":
        (detected,_),_=model.auto_detect_language(samples[:30*16000],n_threads=CPU_THREADS)
    segments=model.transcribe(samples,language=detected,detect_language=False,translate=False,n_threads=CPU_THREADS)
    rows=[]
    for seg in segments:
        # whisper.cpp uses 10ms ticks.
        start=min(duration,max(0,seg.t0/100))
        end=min(duration,max(start,seg.t1/100))
        if seg.text.strip() and end>start:
            rows.append({"start":round(start,3),"end":round(end,3),"text":seg.text.strip()})
    return {"language":detected,"duration":round(duration,3),"text":" ".join(r["text"] for r in rows),"segments":rows}

def timestamp(seconds,sep=","):
    ms=max(0,round(seconds*1000))
    h,ms=divmod(ms,3600000);m,ms=divmod(ms,60000);s,ms=divmod(ms,1000)
    return f"{h:02d}:{m:02d}:{s:02d}{sep}{ms:03d}"

def subtitles(rows,fmt):
    lines=["WEBVTT",""] if fmt=="vtt" else []
    for i,row in enumerate(rows,1):
        if fmt=="srt": lines.append(str(i))
        sep="." if fmt=="vtt" else ","
        lines.extend([f"{timestamp(row['start'],sep)} --> {timestamp(row['end'],sep)}",row["text"],""])
    return "\n".join(lines)+"\n"
