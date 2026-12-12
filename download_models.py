"""Download pinned lightweight CPU models, checking digests before use."""
import hashlib
import os
from pathlib import Path
import urllib.request

ROOT = Path(os.environ.get("MODEL_DIR", "models"))
KOKORO = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/"
ASSETS = [
    ("kokoro-v1.0.int8.onnx", KOKORO + "kokoro-v1.0.int8.onnx", "sha256", "ae315a79b623f244700e4afb9246c46a26066782e049ba174bf3ba433970ee9c"),
    ("voices-v1.0.bin", KOKORO + "voices-v1.0.bin", "sha256", "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"),
    ("ggml-base-q5_1.bin", "https://huggingface.co/ggerganov/whisper.cpp/resolve/f281eb45af861ab5e5297d23694b7d46e090c02c/ggml-base-q5_1.bin", "sha1", "a3733eda680ef76256db5fc5dd9de8629e62c5e7"),
]
def digest(path, algorithm):
    with path.open("rb") as f:
        return hashlib.file_digest(f, algorithm).hexdigest()

def download(name, url, algorithm, expected):
    final = ROOT / name
    if final.is_file() and digest(final, algorithm) == expected:
        print(f"Verified cached {name}", flush=True)
        return
    part = final.with_suffix(final.suffix + ".part")
    try:
        print(f"Downloading {name}...", flush=True)
        with urllib.request.urlopen(url, timeout=120) as response, part.open("wb") as f:
            while chunk := response.read(1024 * 1024):
                f.write(chunk)
        if digest(part, algorithm) != expected:
            raise RuntimeError(f"Checksum mismatch: {name}")
        part.replace(final)
        print(f"Verified {name}: {final.stat().st_size:,} bytes", flush=True)
    finally:
        part.unlink(missing_ok=True)
def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    for asset in ASSETS:
        download(*asset)
if __name__ == "__main__":
    main()
