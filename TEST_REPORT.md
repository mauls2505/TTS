# Verification — v0.4

- Real quantized model files downloaded from pinned release/repository and verified by checksum.
- All 28 Kokoro voice identifiers checked against the voice archive.
- Real Kokoro INT8 CPU inference produced 24 kHz mono WAV (~4.3 seconds).
- Real whisper.cpp base-q5_1 CPU inference through FastAPI transcribed that WAV correctly in English; automatic detection returned English and correct timestamps.
- A synthetic Indonesian sample (generated for testing only using eSpeak-NG) was processed through the Indonesian STT route. Some words were incorrect: the small model trades accuracy for reduced compute/storage. Test with your own recordings.
- Automated API/launcher unit tests cover authentication, validation, export, upload limits, FFmpeg decoding, timestamps, and key generation.
- JavaScript syntax and Python compilation passed.
- All runtime dependencies resolved to binary wheels for Windows x64 / CPython 3.12, including native whisper.cpp, ONNX Runtime and eSpeak-NG. Actual Windows execution and Tailscale setup on the user's laptop have not been tested.
- Performance on the user's laptop is not measured. Actual speed and RAM use depend on hardware, runtime, and input.

The model assets, virtual environment, API key, and generated audio are intentionally not bundled; the installer downloads the assets and creates the key.
