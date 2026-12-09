@echo off
chcp 65001 >nul
if "%~1"=="" (
  echo Glisse un PDF ou un dossier de PDF sur ce fichier, ou ecris : analyser.bat "C:\mes pdf"
  pause
  exit /b 1
)
.venv\Scripts\python.exe -m nahnah_pdf analyser "%~1" --sortie sorties
if exist sorties\rapport.html start "" sorties\rapport.html
pause
