@echo off
setlocal
cd /d "%~dp0"

set "UV=C:\Users\sevar\AppData\Local\hermes\tools\uv-0.13.5-win32-x64\uv.exe"

if not exist "%UV%" (
  echo Tidak menemukan uv.exe di:
  echo %UV%
  echo Aplikasi tidak bisa dijalankan tanpa berkas itu.
  pause
  exit /b 1
)

echo Menjalankan SIPANTAU, tunggu beberapa detik...
start "SIPANTAU server" /min "%UV%" run --quiet --with flask python app.py
timeout /t 5 /nobreak >nul
start "" "http://127.0.0.1:5000"

echo.
echo Aplikasi sudah dibuka di browser: http://127.0.0.1:5000
echo Untuk menghentikan server, tutup jendela "SIPANTAU server" yang sedang minimize.
echo.
pause
endlocal
