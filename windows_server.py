"""Private single-user launcher for Windows (also runs on Linux in tests)."""
from __future__ import annotations
import os
import secrets
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
SETTINGS = ROOT / ".local"
KEY_FILE = SETTINGS / "api-key.txt"

def get_api_key(path=KEY_FILE):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if not path.exists():
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            pass
        else:
            with os.fdopen(fd, "w", encoding="ascii") as f:
                f.write(secrets.token_hex(32) + "\n")
    key = path.read_text(encoding="ascii").strip()
    if len(key) < 32 or any(c.isspace() for c in key):
        raise RuntimeError("Invalid API key file. Restore a strong key before starting.")
    return key

def configure():
    os.chdir(ROOT)
    os.environ["SPEECH_API_KEY"] = get_api_key()
    os.environ.setdefault("MODEL_DIR", str(ROOT / "models"))
    os.environ.setdefault("CPU_THREADS", "2")

def main():
    configure()
    import uvicorn
    print("\nAI Speech Studio - Lite Edition")
    print("Local URL: http://127.0.0.1:8000")
    print("API key file:", KEY_FILE)
    print("Open this file privately and enter the key in the web UI.")
    print("For phone access, use 03_CONNECT_PHONE.cmd in a second window.")
    print("Leave this window running. Stop with Ctrl+C.")
    uvicorn.run("main:app", host="127.0.0.1", port=8000, workers=1,
                limit_concurrency=8, timeout_keep_alive=5)

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("Server failed:", exc, file=sys.stderr)
        raise
