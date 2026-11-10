@echo off
cd /d "%~dp0"
set PYTHONUTF8=1
set PORT=8082
if not exist .env copy .env.example .env >nul
uv sync
if errorlevel 1 (
  echo No se pudo instalar. Revisa que uv este instalado y haya internet.
  pause
  exit /b 1
)
echo Abre http://127.0.0.1:8082 en esta computadora.
echo En iPhone usa la URL HTTPS de Vercel.
echo Configura OPENAI_API_KEY en .env para analizar fotos reales.
uv run python app.py
pause
