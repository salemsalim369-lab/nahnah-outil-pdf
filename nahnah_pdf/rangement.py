"""Rangement : calcule le dossier de destination d'un document (type, date, client) et COPIE le fichier après validation.
Règles : rien n'est jamais supprimé, déplacé, écrasé ni envoyé ; le fichier d'origine reste intact."""
from __future__ import annotations

import csv
import re
import shutil
from datetime import datetime
from pathlib import Path

from .nombres import lire_date

INTERDITS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def nom_sur(texte: str, defaut: str) -> str:
    """Nom de dossier valable sous Windows (caractères interdits retirés, longueur limitée)."""
    propre = INTERDITS.sub("", (texte or "").strip()).strip(". ")
    return propre[:60] or defaut


def dossier_relatif(entree: dict, cfg: dict) -> Path:
    """entree : un résultat du rapport (type_id, champs). Modèle par défaut : {type}/{annee}/{client}."""
    general = cfg.get("general", {})
    cfg_type = next((t for t in cfg["types"] if t["id"] == entree["type_id"]), {})
    modele = cfg_type.get("rangement") or general.get("rangement", "{type}/{annee}/{client}")
    d = lire_date(entree["champs"].get("date"))
    valeurs = {
        "type": nom_sur(entree.get("type_libelle") or entree["type_id"], "Non classe"),
        "annee": str(d.year) if d else "date-inconnue",
        "mois": f"{d.month:02d}" if d else "mois-inconnu",
        "client": nom_sur(entree["champs"].get("client", ""), "client-inconnu"),
        "numero": nom_sur(entree["champs"].get("numero", ""), "sans-numero"),
    }
    try:
        rendu = modele.format(**valeurs)
    except KeyError as e:
        raise SystemExit(f"Modèle de rangement inconnu : {e}. Valeurs possibles : type, annee, mois, client, numero.")
    return Path(*[nom_sur(p, "x") for p in re.split(r"[/\\]", rendu) if p])


def chemin_libre(cible: Path) -> Path:
    """Ne jamais écraser : « facture.pdf » devient « facture (2).pdf » s'il existe déjà."""
    if not cible.exists():
        return cible
    n = 2
    while True:
        essai = cible.with_name(f"{cible.stem} ({n}){cible.suffix}")
        if not essai.exists():
            return essai
        n += 1


def copier(source: Path, racine: Path, relatif: Path) -> Path:
    destination = racine / relatif
    destination.mkdir(parents=True, exist_ok=True)
    cible = chemin_libre(destination / source.name)
    shutil.copy2(source, cible)  # copie : le fichier d'origine reste en place
    return cible


def noter_au_registre(racine: Path, entree: dict, cible: Path) -> None:
    """Ajoute une ligne au registre CSV (créé au premier rangement) : date, type, numéro, client, montants, fichier rangé."""
    registre = racine / "registre.csv"
    nouveau = not registre.exists()
    with open(registre, "a", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        if nouveau:
            w.writerow(["rangé le", "type", "numéro", "date du document", "client", "total HT", "TVA", "total TTC", "fichier rangé"])
        m = entree.get("montants", {})
        w.writerow([datetime.now().strftime("%Y-%m-%d %H:%M"), entree["type_libelle"], entree["champs"].get("numero", ""), entree["champs"].get("date", ""),
                    entree["champs"].get("client", ""), m.get("total_ht") or "", m.get("tva") or "", m.get("total_ttc") or "", str(cible)])
