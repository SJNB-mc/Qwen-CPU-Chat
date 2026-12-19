@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
py -3 -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>&1
if not errorlevel 1 (
  py -3 -X utf8 app.py
  goto end
)
python -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>&1
if not errorlevel 1 (
  python -X utf8 app.py
  goto end
)
echo Please install Python 3.10 or newer with the Python launcher.
:end
pause
