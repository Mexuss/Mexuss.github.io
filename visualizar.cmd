@echo off
cd /d "%~dp0"
python "%~dp0scripts\preview.py"
if errorlevel 1 pause
