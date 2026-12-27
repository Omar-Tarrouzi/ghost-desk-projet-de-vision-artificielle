@echo off
setlocal
cd /d "%~dp0demos\gesture-mouse" || exit /b 1
echo GhostDesk - 1 Webcam     2 Simulation souris     3 Clavier sans camera
echo             4 Bureau 1 index     5 Bureau 2 index     6 Clavier Windows
choice /c 123456 /n /m "Mode [1/2/3/4/5/6] ? "
set "NUM=%ERRORLEVEL%"
if "%NUM%"=="3" (
  set "MODE=--desk-test"
) else if "%NUM%"=="2" (
  set "MODE=--replay"
) else (
  set "MODE=--camera 0"
  choice /c 12 /n /m "Camera 1 = 0, 2 = 1401 (PC de presentation) ? "
  if errorlevel 2 set "MODE=--camera 1401"
)
if "%NUM%"=="4" set "MODE=--desk %MODE%"
if "%NUM%"=="5" set "MODE=--desk-two %MODE%"
if "%NUM%"=="6" set "MODE=--windows-keyboard %MODE%"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -u mouse_demo.py %MODE%
) else (
  uv run --locked --python 3.11 python -u mouse_demo.py %MODE%
)
if errorlevel 1 pause
