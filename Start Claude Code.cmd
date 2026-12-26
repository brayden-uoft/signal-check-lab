@echo off
node "%~dp0companion\launch-claude.cjs"
if errorlevel 1 pause
