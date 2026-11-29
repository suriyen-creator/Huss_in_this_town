@echo off
setlocal
set SCRIPT_DIR=%~dp0
python "%SCRIPT_DIR%watcher.py" %*
if errorlevel 1 (
  echo.
  echo Failed to start. Make sure Python 3 and numpy are installed:
  echo   pip install -r "%SCRIPT_DIR%requirements.txt"
  pause
)
