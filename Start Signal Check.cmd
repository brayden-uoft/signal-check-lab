@echo off
setlocal
cd /d "%~dp0"
if not defined INKLING_HOME if exist "%LOCALAPPDATA%\signal-check-inkling-home.txt" set /p INKLING_HOME=<"%LOCALAPPDATA%\signal-check-inkling-home.txt"
start "" pythonw.exe companion\start.py

