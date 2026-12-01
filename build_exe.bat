@echo off
set "PY_EXE=c:\Users\Alejandro\Antigravity\Automatizacion-Coord\python\python.exe"
if not exist "%PY_EXE%" set "PY_EXE=python"

echo ========================================================
echo Encapsulando BotPicadas.exe (Python + Web UI integrado)
echo ========================================================
"%PY_EXE%" build_exe.py
pause
