import io
import shutil
import unittest
import wave
from unittest.mock import patch
from fastapi.testclient import TestClient
import main
import engine

def silent_wav():
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setparams((1, 2, 16000, 16000, "NONE", "not compressed"))
        w.writeframes(b"\0\0" * 16000)
    return buf.getvalue()

FAKE_TRANSCRIPT = {"language": "id", "duration": 1.0, "text": "Halo.",
                   "segments": [{"start": 0.1, "end": 0.9, "text": "Halo."}]}

class ApiTests(unittest.TestCase):
    def setUp(self):
        self.auth = patch.object(main, "API_KEY", "test-key")
        self.auth.start()
        self.client = TestClient(main.app)
        self.headers = {"x-api-key": "test-key"}

    def tearDown(self):
        self.client.close()
        self.auth.stop()

    def test_home_health_and_auth(self):
        self.assertIn("Speech Studio", self.client.get("/").text)
        self.assertEqual(self.client.get("/api/health").json()["status"], "ok")
        self.assertEqual(self.client.get("/api/voices").status_code, 401)
        self.assertEqual(len(self.client.get("/api/voices", headers=self.headers).json()), 28)

    def test_tts_validation_and_response(self):
        for body in [{"text": " "}, {"text": "hi", "voice": "../../etc"}, {"text": "hi", "speed": 50}]:
            self.assertEqual(self.client.post("/api/tts", json=body, headers=self.headers).status_code, 422)
        with patch.object(engine, "speak", return_value=silent_wav()) as mocked:
            r = self.client.post("/api/tts", json={"text": "Halo"}, headers=self.headers)
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r.headers["content-type"], "audio/wav")
            mocked.assert_called_once_with("Halo", "af_heart", 1.0)

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg is required")
    def test_transcript_and_export(self):
        # Real FFmpeg decode; controlled inference output to test API serialization.
        for fmt in ("json", "txt", "srt", "vtt"):
            with patch.object(engine, "transcribe", return_value=FAKE_TRANSCRIPT):
                r = self.client.post("/api/transcribe", headers=self.headers,
                                     files={"file":("recording.wav", silent_wav(), "audio/wav")},
                                     data={"output":fmt})
                self.assertEqual(r.status_code, 200, r.text)
                self.assertIn("Halo.", r.text)
                if fmt == "srt":
                    self.assertIn("00:00:00,100 --> 00:00:00,900", r.text)
                if fmt == "vtt":
                    self.assertTrue(r.text.startswith("WEBVTT"))

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg is required")
    def test_invalid_audio(self):
        r = self.client.post("/api/transcribe", headers=self.headers,
                             files={"file":("bad.wav", b"bad", "audio/wav")})
        self.assertEqual(r.status_code, 422, r.text)

    def test_size_limit(self):
        with patch.object(main, "MAX_BYTES", 10):
            r = self.client.post("/api/transcribe", headers=self.headers,
                                 files={"file":("large.wav", b"x"*20, "audio/wav")})
            self.assertEqual(r.status_code, 413)

    def test_timestamp_rounding(self):
        self.assertEqual(engine.timestamp(59.9999), "00:01:00,000")

if __name__ == "__main__":
    unittest.main()
