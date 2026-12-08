@echo off
setlocal EnableExtensions EnableDelayedExpansion
cd /d "%~dp0"
set "PROJECT_ROOT=%CD%"
title Build CYS MediaConverter v2.2 - Windows Release
color 0A

set "VERSION=2.2"
set "RELEASE=release"

cls
echo ============================================================
echo       CYS MEDIACONVERTER v%VERSION% - WINDOWS RELEASE BUILD
echo ============================================================
echo.
echo Target Output:
echo   release\CYSMediaConverter_Portable.exe
echo   release\CYSMediaConverter_Setup_v%VERSION%.exe
echo.

REM 1. Check Python
set "PYEXE=python"
%PYEXE% --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python tidak ditemukan di PATH.
    goto :FAIL
)

echo [1/6] Memeriksa dependensi build...
%PYEXE% -m pip install --disable-pip-version-check -r requirements.txt pyinstaller pillow >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Gagal menyiapkan dependensi build.
    goto :FAIL
)

echo [2/6] Memastikan FFmpeg binary internal tersedia...
if not exist "bin\ffmpeg.exe" (
    echo [ERROR] bin\ffmpeg.exe tidak ditemukan.
    goto :FAIL
)

echo [3/6] Membersihkan direktori build lama...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist "%RELEASE%" rmdir /s /q "%RELEASE%"
mkdir "%RELEASE%"

echo [4/6] Build Aplikasi PORTABLE (Single EXE)...
%PYEXE% -m PyInstaller --noconfirm --clean CypressMediaConverter_Portable.spec
if errorlevel 1 goto :FAIL
if not exist "dist\CypressMediaConverter_Portable.exe" (
    echo [ERROR] Gagal membuat portable executable.
    goto :FAIL
)
copy /y "dist\CypressMediaConverter_Portable.exe" "%RELEASE%\CYSMediaConverter_Portable.exe" >nul
copy /y "dist\CypressMediaConverter_Portable.exe" "%RELEASE%\CypressMediaConverter_Portable.exe" >nul

echo [5/6] Build Aplikasi ONEDIR (untuk Installer)...
%PYEXE% -m PyInstaller --noconfirm CypressMediaConverter_Installed.spec
if errorlevel 1 goto :FAIL
if not exist "dist\CypressMediaConverter_Installed\CypressMediaConverter.exe" (
    echo [ERROR] Gagal membuat onedir dist.
    goto :FAIL
)

echo [6/6] Mengompilasi Installer Windows (Inno Setup)...
set "ISCC="
if exist "%LocalAppData%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LocalAppData%\Programs\Inno Setup 6\ISCC.exe"
if not defined ISCC if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not defined ISCC if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"

if not defined ISCC (
    echo [WARNING] Inno Setup 6 ISCC.exe tidak ditemukan.
    echo Portable EXE tetap berhasil dibuat di folder release.
    goto :SKIPINSTALLER
)

"%ISCC%" /DProjectRoot="%PROJECT_ROOT%" "%PROJECT_ROOT%\installer\CypressMediaConverter.iss"
if errorlevel 1 (
    echo [WARNING] Kompilasi Inno Setup mengalami error.
    goto :SKIPINSTALLER
)

:SKIPINSTALLER
%PYEXE% -c "import os, hashlib; r='release'; [open(os.path.join(r, 'SHA256SUMS.txt'), 'w').write('\n'.join([f'{hashlib.sha256(open(os.path.join(r, f), \"rb\").read()).hexdigest()}  {f}' for f in os.listdir(r) if f.endswith('.exe')]) + '\n')]" >nul 2>&1
%PYEXE% -c "import os, datetime; open('release/BUILD_INFO.txt', 'w', encoding='utf-8').write(f'CYS MediaConverter v%VERSION%\nBuild Date: {datetime.datetime.now()}\nEngine: FFmpeg 7.1 + Web-Desktop Modern Dark UI\nFeatures: Audio MP3, Video MP4 (720p/1080p/4K, H.264/HEVC), Custom Naming\n')" >nul 2>&1

echo.
echo ============================================================
echo                      BUILD BERHASIL!
echo ============================================================
echo.
echo File output tersedia di: %CD%\%RELEASE%
echo.
if exist "%RELEASE%\CypressMediaConverter_Portable.exe" echo   [PORTABLE]  : CypressMediaConverter_Portable.exe
if exist "%RELEASE%\CypressMediaConverter_Setup_v%VERSION%.exe" echo   [INSTALLER] : CypressMediaConverter_Setup_v%VERSION%.exe
echo.
explorer "%CD%\%RELEASE%"
pause
exit /b 0

:FAIL
echo.
echo ============================================================
echo [ERROR] PROSES BUILD GAGAL. Periksa pesan error di atas.
echo ============================================================
pause
exit /b 1
