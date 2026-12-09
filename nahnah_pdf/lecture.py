"""Lecture d'un PDF : texte et tableaux (pdfplumber), lecture par OCR (pytesseract) des pages scannées.
Le fichier d'origine n'est jamais modifié : il est ouvert en lecture seule."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import pdfplumber


@dataclass
class PageLue:
    numero: int
    texte: str
    tableaux: list[list[list[str]]] = field(default_factory=list)  # tableau → lignes → cellules
    par_ocr: bool = False


@dataclass
class Lecture:
    chemin: Path
    pages: list[PageLue] = field(default_factory=list)
    avertissements: list[str] = field(default_factory=list)

    @property
    def texte(self) -> str:
        return "\n".join(p.texte for p in self.pages)

    @property
    def tableaux(self) -> list[list[list[str]]]:
        return [t for p in self.pages for t in p.tableaux]


def _ocr(page, langue: str) -> str:
    """Lecture d'une page scannée. Lève une erreur claire si Tesseract n'est pas installé."""
    import pytesseract  # importé ici : l'OCR reste facultatif

    image = page.to_image(resolution=300).original
    return pytesseract.image_to_string(image, lang=langue)


def lire_pdf(chemin: Path, ocr: bool = True, langue_ocr: str = "fra", seuil_texte: int = 30) -> Lecture:
    lecture = Lecture(chemin=chemin)
    try:
        pdf = pdfplumber.open(str(chemin))
    except Exception as e:  # PDF protégé, corrompu, pas un PDF
        lecture.avertissements.append(f"Lecture impossible : {e}")
        return lecture
    with pdf:
        for i, page in enumerate(pdf.pages, start=1):
            texte = (page.extract_text() or "").strip()
            tableaux: list[list[list[str]]] = []
            try:
                for t in page.extract_tables():
                    propre = [[(c or "").replace("\n", " ").strip() for c in ligne] for ligne in t if ligne]
                    if propre:
                        tableaux.append(propre)
            except Exception as e:
                lecture.avertissements.append(f"Page {i} : tableaux illisibles ({e})")
            par_ocr = False
            if len(texte) < seuil_texte:  # page sans texte : PDF scanné ou image
                if ocr:
                    try:
                        texte = _ocr(page, langue_ocr).strip()
                        par_ocr = True
                    except Exception as e:
                        lecture.avertissements.append(
                            f"Page {i} : PDF scanné, lecture par OCR impossible ({type(e).__name__}). "
                            "Installe Tesseract (voir le guide) ou désactive l'OCR dans la configuration."
                        )
                else:
                    lecture.avertissements.append(f"Page {i} : aucun texte (PDF scanné ?) et l'OCR est désactivé.")
            lecture.pages.append(PageLue(numero=i, texte=texte, tableaux=tableaux, par_ocr=par_ocr))
    if any(p.par_ocr for p in lecture.pages):
        lecture.avertissements.append("Texte lu par OCR : relis les chiffres avec soin, l'OCR peut se tromper.")
    return lecture
