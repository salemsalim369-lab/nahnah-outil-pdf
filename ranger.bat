@echo off
chcp 65001 >nul
.venv\Scripts\python.exe -m nahnah_pdf ranger sorties\rapport.json --destination Classement
pause
