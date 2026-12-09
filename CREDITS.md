# Crédits et licences

NAHNAH Outil PDF est écrit par NAHNAH AI (licence MIT, voir `LICENSE`). Il s'appuie sur ces briques open source, installées par `installer.bat` (rien n'est copié dans le code de l'outil) :

| Brique | Rôle | Licence |
|---|---|---|
| [pdfplumber](https://github.com/jsvine/pdfplumber) | lecture du texte et des tableaux des PDF | MIT |
| pdfminer.six, Pillow, pypdfium2 (installés avec pdfplumber) | lecture bas niveau et images des pages | MIT, HPND, Apache-2.0 / BSD-3 |
| [pytesseract](https://github.com/madmaze/pytesseract) | lecture par OCR des PDF scannés (facultatif) | Apache-2.0 |
| [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) | moteur d'OCR, à installer à part si tu as des PDF scannés | Apache-2.0 |

## Projets examinés, aucun code copié
- **OpenJarvis** (open-jarvis/OpenJarvis, Apache-2.0, maintenu) : son outil PDF a servi d'inspiration pour la découpe en étapes (lire, calculer, ranger). Le code de NAHNAH Outil PDF est une version indépendante.
- **claude-office-skills** (claude-office-skills/skills, MIT) : les idées des skills « pdf-extraction » et « table-extractor » ont inspiré la lecture des tableaux. Aucun code n'en est repris.
- **Camelot** (MIT) et **pypdf** (BSD-3) ont été étudiés puis écartés : Camelot demande Ghostscript (installation lourde sous Windows), pdfplumber suffit pour les tableaux.

Les licences ont été relevées le 9 décembre 2026 sur les pages officielles des projets (PyPI et GitHub). Vérifie-les à nouveau avant toute redistribution des dépendances.
