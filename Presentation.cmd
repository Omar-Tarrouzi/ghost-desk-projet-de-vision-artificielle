@echo off
setlocal
cd /d "%~dp0demos\gesture-mouse" || exit /b 1
echo GhostDesk - 1 Webcam     2 Simulation souris     3 Clavier sans camera
choice /c 123 /n /m "Mode [1/2/3] ? "
if errorlevel 3 (
  set "MODE=--desk-test"
) else if errorlevel 2 (
  set "MODE=--replay"
) else (
  set "MODE=--camera 0"
  choice /c 12 /n /m "Camera 1 = 0, 2 = 1401 (PC de presentation) ? "
  if errorlevel 2 set "MODE=--camera 1401"
)
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -u mouse_demo.py %MODE%
) else (
  uv run --locked --python 3.11 python -u mouse_demo.py %MODE%
)
if errorlevel 1 pause
