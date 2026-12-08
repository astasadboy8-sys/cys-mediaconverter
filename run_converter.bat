@echo off
title CYS MediaConverter
cd /d "%~dp0"

echo ===================================================
echo             CYS MEDIACONVERTER PRO
echo ===================================================
echo Memeriksa dependensi...

python -c "import flask, webview, imageio_ffmpeg" >nul 2>&1
if %errorlevel% neq 0 (
    echo Menginstal dependensi yang diperlukan...
    python -m pip install -r requirements.txt
    if %errorlevel% neq 0 (
        echo [!] Gagal menginstal dependensi. Pastikan koneksi internet aktif.
        pause
        exit /b 1
    )
)

echo Membuka aplikasi...
start "" pythonw main.py
exit /b 0
