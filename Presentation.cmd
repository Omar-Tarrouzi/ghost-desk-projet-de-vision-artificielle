@echo off
setlocal
cd /d "%~dp0demos\gesture-mouse" || exit /b 1
echo GhostDesk - 1 Webcam     2 Simulation sans camera
choice /c 12 /n /m "Mode [1/2] ? "
if errorlevel 2 (
  set "MODE=--replay"
) else (
  set "MODE=--camera 1401"
)
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -u mouse_demo.py %MODE%
) else (
  uv run --locked --python 3.11 python -u mouse_demo.py %MODE%
)
if errorlevel 1 pause
