@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo %CD% | findstr /i /c:"\Temp\" >nul
if not errorlevel 1 (
  echo Tu es dans le zip. Ferme cette fenetre, fais un clic droit sur le zip, "Extraire tout", puis relance ce fichier depuis le dossier extrait.
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  echo L'outil n'est pas installe. Double-clique d'abord sur installer.bat, attends "Installation terminee", puis recommence.
  pause
  exit /b 1
)
if "%~1"=="" (
  echo Glisse un PDF ou un dossier de PDF sur ce fichier, ou ecris : analyser.bat "C:\mes pdf"
  pause
  exit /b 1
)
.venv\Scripts\python.exe -m nahnah_pdf analyser "%~1" --sortie sorties
if exist sorties\rapport.html start "" sorties\rapport.html
pause
