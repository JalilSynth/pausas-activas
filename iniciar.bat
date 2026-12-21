@echo off
chcp 65001 >nul
cd /d "%~dp0"
rem Sin instalar nada: solo usa el Python que ya tienes (3.10 o más nuevo).
set "PY="
py -3 -c "import tkinter, sys; sys.exit(sys.version_info < (3, 10))" >nul 2>&1 && set "PY=pyw -3"
if not defined PY python -c "import tkinter, sys; sys.exit(sys.version_info < (3, 10))" >nul 2>&1 && set "PY=pythonw"
if not defined PY (
  echo No encontré Python 3.10 o más nuevo. Instálalo desde https://www.python.org/downloads/
  pause
  exit /b 1
)
start "" %PY% pausas.pyw
