@echo off
cd /d "%~dp0"
py -3.12 scripts\setup.py
if errorlevel 1 (
  echo No se pudo ejecutar Python 3.12. Sigue README.md para configurar el entorno.
  pause
  exit /b 1
)
docker compose up --build -d
if errorlevel 1 (
  echo No se pudo iniciar Docker. Abre Docker Desktop y revisa README.md.
  pause
  exit /b 1
)
echo Abre http://localhost:8000 y copia API_KEY de .env al panel.
echo n8n: http://localhost:5678
pause
