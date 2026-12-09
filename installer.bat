@echo off
chcp 65001 >nul
echo === Installation de NAHNAH Outil PDF ===
where py >nul 2>nul
if errorlevel 1 (
  echo Python n'est pas installe. Installe Python 3.11 ou plus depuis https://www.python.org/downloads/ en cochant "Add Python to PATH", puis relance ce fichier.
  pause
  exit /b 1
)
py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3,11) else 1)"
if errorlevel 1 (
  echo Il faut Python 3.11 ou plus. Installe-le depuis https://www.python.org/downloads/ puis relance ce fichier.
  pause
  exit /b 1
)
py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt
if not exist config.toml copy config-exemple.toml config.toml
echo.
echo Installation terminee. Etape suivante : glisse un dossier de PDF sur "analyser.bat" (voir GUIDE-UTILISATION.md).
pause
