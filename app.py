"""Interface web Streamlit de NAHNAH Outil PDF : on glisse des PDF, on lit le rapport de relecture.
Rien n'est enregistré : les fichiers sont traités dans un dossier temporaire supprimé aussitôt après l'analyse."""
import re
import tempfile
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from nahnah_pdf.analyse import analyser, charger_config
from nahnah_pdf.lecture import lire_pdf
from nahnah_pdf.rangement import dossier_relatif
from nahnah_pdf.rapport import ecrire_html, vers_dict

CONFIG = Path(__file__).parent / "config-exemple.toml"

st.set_page_config(page_title="NAHNAH Outil PDF", page_icon="📄", layout="centered")
st.title("📄 NAHNAH Outil PDF")
st.write("Glisse tes PDF (devis, factures, relevés) : l'outil lit, recalcule et te montre un rapport de relecture.")

# Message de confidentialité, toujours visible
st.warning(
    "⚠️ **Tes PDF sont envoyés sur un serveur le temps de l'analyse.** "
    "Ils ne sont pas enregistrés : ils sont traités en mémoire/dossier temporaire puis supprimés. "
    "N'envoie pas de documents confidentiels que tu ne veux pas faire transiter par un serveur ; "
    "pour ces documents, utilise la version installée sur ton ordinateur."
)

fichiers = st.file_uploader("Dépose tes PDF ici", type=["pdf"], accept_multiple_files=True)
sans_ocr = st.checkbox("Ne pas essayer de lire les PDF scannés (OCR)", value=False)

if fichiers and st.button("Analyser", type="primary"):
    cfg = charger_config(CONFIG)
    ocr = cfg["general"].get("ocr", True) and not sans_ocr
    entrees = []
    with tempfile.TemporaryDirectory() as tmp:  # supprimé automatiquement à la sortie du bloc
        dossier = Path(tmp)
        for i, f in enumerate(fichiers):
            chemin = dossier / f"{i}.pdf"
            chemin.write_bytes(f.getvalue())
            lecture = lire_pdf(chemin, ocr=ocr, langue_ocr=cfg["general"].get("ocr_langue", "fra"))
            res = analyser(lecture, cfg)
            res.fichier = f.name
            entree = vers_dict(res, chemin, "")
            entree["destination_proposee"] = (dossier_relatif(entree, cfg) / f.name).as_posix()
            entree["chemin"] = ""  # aucune trace du chemin temporaire
            entrees.append(entree)
        html = ecrire_html(entrees, dossier).read_text(encoding="utf-8")
    # On ne garde que les cartes de résultats (les consignes du rapport concernent la version ordinateur)
    cartes = "".join(re.findall(r"<section>.*?</section>", html, flags=re.S))
    style = re.search(r"<style>.*?</style>", html, flags=re.S).group(0)
    st.success(f"{len(entrees)} document(s) analysé(s). Rien n'a été enregistré sur le serveur.")
    components.html(style + cartes, height=800, scrolling=True)
