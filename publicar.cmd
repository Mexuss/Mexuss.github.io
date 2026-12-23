@echo off
cd /d "%~dp0"
python -m pip install --target .packages -r requirements.txt
if errorlevel 1 exit /b 1
python scripts/publish.py %*
if errorlevel 1 exit /b 1
echo.
echo Conversao concluida. Execute visualizar.cmd para abrir o leitor.
pause
