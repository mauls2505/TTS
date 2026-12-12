# AI Speech Studio — Lite v0.4

Aplikasi FastAPI untuk laptop sebagai server CPU lokal, dengan akses pribadi dari HP melalui Tailscale. Tidak memerlukan kartu kredit, API TTS/STT berbayar atau hosting cloud.

## Engine
| Fitur | Engine | Model |
|---|---|---|
| TTS | Kokoro ONNX Runtime CPU | Kokoro 82M v1.0 INT8 |
| STT | whisper.cpp native melalui pywhispercpp | ggml-base-q5_1 (multilingual) |

- 28 preset suara Inggris US/UK, WAV mono 24 kHz, pengaturan kecepatan.
- Transkripsi audio/video Indonesia, Inggris, atau deteksi bahasa otomatis; TXT, JSON, SRT, VTT.
- **Kokoro standar bukan voice cloning.** Bahasa Indonesia tidak didukung resmi oleh Kokoro; Bahasa Indonesia tersedia pada STT.
- Tidak menggunakan PyTorch, Piper, Pocket TTS, maupun Faster-Whisper.
- Model total sekitar 202 MB (193 MiB), diunduh dan diverifikasi otomatis. Ukuran ini adalah file model, bukan kebutuhan RAM. Siapkan ruang tambahan untuk Python, dependensi, dan unggahan sementara.
- Dua thread CPU secara default, satu pekerjaan inferensi dalam satu waktu. Cache model lawan dilepas saat berpindah mode untuk mengurangi penggunaan RAM, tetapi pelepasan RAM aktual tergantung runtime.
- Engine harus dimuat ulang saat pertama dipakai atau berpindah mode. Waktu inferensi bergantung laptop dan panjang input.

## Instalasi di Windows 10/11 x64

Ekstrak ZIP ke folder **baru** agar tidak menggunakan virtual environment versi sebelumnya. Data dan proyek lama tidak perlu dihapus.

1. Pasang Python 3.11 atau 3.12 x64 dari https://www.python.org/downloads/windows/ jika belum ada.
2. Pastikan FFmpeg tersedia di PATH (`ffmpeg -version` pada CMD).
3. Klik dua kali `01_INSTALL.cmd`. Ini membuat virtual environment, memasang wheel Python/ONNX/whisper.cpp, mengunduh model dengan checksum, dan membuat API key acak. Internet dibutuhkan saat instalasi.
4. Klik dua kali `02_START_SERVER.cmd`. Jangan tutup jendelanya selama server digunakan.
5. Buka http://127.0.0.1:8000 di laptop. Salin isi `.local/api-key.txt` ke kolom API key.
6. Jika ingin memeriksa instalasi, jalankan `04_TEST.cmd` dengan server dihentikan. Tes membuat audio Inggris sungguhan dengan Kokoro dan mentranskripsikannya kembali melalui whisper.cpp.

Jika wheel native gagal dimuat karena DLL yang hilang, instal Microsoft Visual C++ Redistributable x64 resmi (https://learn.microsoft.com/cpp/windows/latest-supported-vc-redist). Jangan unduh DLL acak.

## Akses dari HP (private)

1. Pasang Tailscale dari https://tailscale.com/download/ di laptop dan HP.
2. Masuk dengan akun yang sama; pastikan kedua perangkat terhubung.
3. Jalankan `02_START_SERVER.cmd` di laptop, kemudian `03_CONNECT_PHONE.cmd` di jendela lain.
4. Jika Tailscale meminta mengaktifkan HTTPS/MagicDNS, ikuti petunjuk resmi pada terminal.
5. Buka URL HTTPS `*.ts.net` yang dicetak terminal di browser HP. Masukkan API key pribadi.
6. Saat selesai, Ctrl+C pada jendela Serve dan server. Jangan gunakan Funnel atau port forwarding jika hanya memerlukan akses pribadi.

Laptop harus tetap menyala, terhubung internet dan tidak sleep. Server tidak mengirim audio ke API AI cloud. Tailscale Personal memiliki paket gratis; syarat layanan dapat berubah.

## API
Dokumentasi: `/docs` (endpoint API memerlukan header `X-API-Key` saat dijalankan dengan launcher).
- GET `/api/health`: status server dan model.
- GET `/api/voices`: daftar suara.
- POST `/api/tts`: JSON `{"text":"Hello world","voice":"af_heart","speed":1.0}`, balasan WAV.
- POST `/api/transcribe`: multipart field `file`, `language` (auto/id/en), `output` (json/txt/srt/vtt).

Batas standar: 5.000 karakter TTS, 50 MB unggahan, maksimal 15 menit audio. Audio unggahan disimpan sementara untuk FFmpeg dan dihapus setelah proses. Server bind ke 127.0.0.1. API key tidak disertakan dalam ZIP.

## Referensi dan lisensi
- Kokoro model: https://huggingface.co/hexgrad/Kokoro-82M (Apache-2.0)
- Kokoro ONNX: https://github.com/thewh1teagle/kokoro-onnx (MIT)
- whisper.cpp: https://github.com/ggml-org/whisper.cpp (MIT)
- pywhispercpp: https://github.com/absadiki/pywhispercpp
- Model whisper.cpp: https://huggingface.co/ggerganov/whisper.cpp
- Tailscale Serve: https://tailscale.com/kb/1312/serve
