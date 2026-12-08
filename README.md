# 🎬 CYS MediaConverter (Universal Audio & Video Converter)

Aplikasi konverter media serbaguna (Audio & Video) modern berbasis Python & FFmpeg 7.1.

Dirancang untuk mengubah berbagai format audio dan video (**WebM, MP4, MKV, MOV, HEVC/H.265, WAV, AAC, FLAC, dll.**) menjadi **MP4 (Video)** atau **MP3 (Audio)** berkualitas tinggi dengan kontrol resolusi, bitrate preset dinamis, FPS, dan penamaan kustom.

---

## ✨ Fitur Utama

### 1. 🎬 Mode Video (WebM, MKV, MOV, HEVC -> MP4)
- **Deteksi Otomatis HEVC / H.265**:
  - Semua video dari iPhone (`.mov` HEVC), kamera GoPro, rekaman HP Samsung, atau file `.hevc`/`.h265` otomatis terdeteksi dan dikonversi ke **MP4 standar universal** (terbaca lancar di semua perangkat).
- **Pengaturan Resolusi (Preset)**:
  - `720p` (HD 1280x720)
  - `1080p` (Full HD 1920x1080)
  - `4K` (Ultra HD 3840x2160)
  - `Original` (Pertahankan resolusi bawaan)
- **Bitrate**:
  - `Auto` (rekomendasi): kualitas konstan, tidak pernah lebih besar dari bitrate sumber.
  - `Original`: tanpa kompres, video disalin apa adanya bila resolusi/FPS/codec tidak berubah.
  - Angka tetap per resolusi (mis. 2500k, 4000k, 15000k), otomatis dibatasi maksimal bitrate sumber.
- **Framerate (FPS)**:
  - `30 FPS`, `60 FPS`, atau `Original`
- **Pilihan Codec Video**:
  - `H.264 (Universal MP4)`: Standar paling kompatibel untuk semua pemutar, browser web, TV, dan mobil.
  - `H.265 / HEVC`: Kompresi hemat hingga 50% lebih kecil pada kualitas gambar yang sama.
- **Custom Output Name (Penomoran Berurutan Otomatis)**:
  - Isi misal `stream` -> Otomatis menghasilkan `stream_1.mp4`, `stream_2.mp4`, dst.

### 2. 🎵 Mode Audio (Semua File -> MP3)
- Mengubah WAV, AAC, M4A, FLAC, OGG, WMA, OPUS ke MP3.
- **Normalisasi Volume (EBU R128)**: Meratakan suara pelan tanpa pecah (*anti-clipping*).
- **Filter Kejernihan Vokal (Clarity EQ)**: Memotong gemuruh rendah dan menonjolkan artikulasi vokal pembicara.
- Default preset: **`🎵 Musik Seimbang (Hemat & Jernih)`** (128 kbps Stereo).

### 3. 🎙️ Mode Ekstrak Audio (Video -> MP3)
- Mengambil suara langsung dari video MP4, WebM, MKV menjadi file MP3 murni.

### 4. 🖼️ Mode Kompres Gambar
- JPG / PNG / WebP, target ukuran (mis. maks 2 MB untuk thumbnail YouTube), resize & crop 16:9 / 1:1 / 4:3.

### 5. 🎨 Desain & UI Modern
- **Logo Universal Media**: Ikon modern bertema media play & converter ring (bukan hanya audio spectrum).
- **Tipografi Studio**: Menggunakan font geometris modern **`Bahnschrift`** dan **`Segoe UI`**.
- **Tata Letak Sejajar Presisi**: Kolom antrean sejajar 100% tegak lurus dengan header (0px diff).
- **Drag & Drop**: Seret file atau folder langsung dari Windows Explorer.

---

## 🚀 Cara Menjalankan & Instalasi

### 1. Versi Siap Pakai
Unduh dari halaman **Releases** di GitHub:
- **`CYSMediaConverter_Portable.exe`**: tanpa instalasi dan tanpa Python, cukup double-click (bisa dari flashdisk).
- **`CYSMediaConverter_Setup_v2.2.exe`**: installer Windows (Inno Setup 6), membuat shortcut Desktop & Start Menu serta uninstaller.

### 2. Menjalankan dari Source Code
- Klik ganda:
  ```
  run_converter.bat
  ```
- Atau via CLI:
  ```bash
  # Mode Audio:
  python convert_cli.py lagu.wav -b 128k

  # Mode Video:
  python convert_cli.py video.webm --mode video --res 1080p --fps 30 -b 5000k --custom-name stream
  ```

> FFmpeg tidak disertakan di repo ini (ukurannya ~85 MB). Saat dijalankan dari source, aplikasi otomatis memakai FFmpeg dari paket `imageio-ffmpeg` atau dari PATH. Untuk build `.exe`, taruh `ffmpeg.exe` (build Windows dari https://www.gyan.dev/ffmpeg/builds/ atau https://github.com/BtbN/FFmpeg-Builds) di `binfmpeg.exe`.

### 🔨 Cara Re-Build Executable & Installer
Cukup klik ganda:
```
BUILD_RELEASE.bat
```

---

## 📝 Riwayat Versi

### v2.2
- **Kualitas video terjaga**: bitrate *Auto* kini memakai mode kualitas konstan (CRF) yang tidak melebihi bitrate sumber; *Original* menyalin video tanpa encode ulang bila resolusi/FPS/codec tidak berubah.
- Tidak ada lagi upscale; video portrait (HP) di-scale dengan benar; FPS hanya diturunkan, tidak dinaikkan.
- Pilihan H.265/HEVC, format gambar PNG/WebP, target ukuran & kualitas gambar kini benar-benar dipakai.
- Audio "Pertahankan Asli" tidak lagi dipaksa stereo.
- File hasil tidak lagi menimpa file yang sudah ada (otomatis `nama (2).mp4`).
- Drag & drop file dari Explorer ke jendela aplikasi.
- Batal konversi tidak meninggalkan file setengah jadi.

### v2.1
- Rilis pertama UI web-desktop (pywebview).
