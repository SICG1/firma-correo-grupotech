@echo off
chcp 65001 >nul
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  echo Falta instalar Python. Se descarga gratis desde https://www.python.org/downloads/
  echo Luego vuelve a abrir este archivo.
  pause
  exit /b 1
)
echo Preparando lo necesario. La primera vez puede tardar unos minutos.
if not exist ".entorno\Scripts\python.exe" py -3 -m venv .entorno
".entorno\Scripts\python.exe" -m pip install --quiet --disable-pip-version-check -r requirements.txt
if errorlevel 1 (
  echo No se pudieron instalar los componentes. Revisa que tengas internet y prueba de nuevo.
  pause
  exit /b 1
)
".entorno\Scripts\python.exe" -X utf8 firma.py
if not errorlevel 1 start "" "salida"
pause
