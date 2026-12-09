"""Lecture des montants et des dates écrits à la française ou à l'anglaise (code déterministe, aucun modèle d'IA)."""
from __future__ import annotations

import re
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

CENTIMES = Decimal("0.01")
MOIS = {
    "janvier": 1, "février": 2, "fevrier": 2, "mars": 3, "avril": 4, "mai": 5, "juin": 6,
    "juillet": 7, "août": 8, "aout": 8, "septembre": 9, "octobre": 10, "novembre": 11, "décembre": 12, "decembre": 12,
}


def arrondir(valeur: Decimal) -> Decimal:
    """Arrondi commercial au centime (0,005 devient 0,01)."""
    return valeur.quantize(CENTIMES, rounding=ROUND_HALF_UP)


def lire_montant(texte: str | None) -> Decimal | None:
    """« 1 234,56 € », « 1.234,56 », « 1,234.56 », « -12,5 » → Decimal. Renvoie None si ce n'est pas un nombre."""
    if texte is None:
        return None
    t = str(texte).strip()
    if not t:
        return None
    negatif = t.startswith("-") or t.startswith("−") or (t.startswith("(") and t.endswith(")"))
    t = re.sub(r"(?i)eur(os?)?|€|\$|£", "", t)
    t = re.sub(r"[\s  '’]", "", t).strip("()-−+")
    if not re.fullmatch(r"[\d.,]+", t) or not re.search(r"\d", t):
        return None
    if "," in t and "." in t:
        # Le dernier séparateur est la virgule décimale
        decimal = "," if t.rfind(",") > t.rfind(".") else "."
        milliers = "." if decimal == "," else ","
        t = t.replace(milliers, "").replace(decimal, ".")
    elif "," in t or "." in t:
        sep = "," if "," in t else "."
        morceaux = t.split(sep)
        # « 1,234 » ou « 1.234.567 » : séparateur de milliers ; « 12,5 » ou « 12,50 » : décimale
        if len(morceaux) > 2 or (len(morceaux) == 2 and len(morceaux[1]) == 3 and len(morceaux[0]) <= 3 and morceaux[0] != "0"):
            t = "".join(morceaux)
        else:
            t = ".".join(morceaux)
    try:
        v = Decimal(t)
    except InvalidOperation:
        return None
    return -v if negatif else v


def lire_date(texte: str | None) -> date | None:
    """« 12/03/2026 », « 2026-03-12 », « 12 mars 2026 », « 12.03.26 » → date. None si illisible."""
    if not texte:
        return None
    t = texte.strip().lower()
    m = re.search(r"(\d{4})-(\d{1,2})-(\d{1,2})", t)
    if m:
        return _date(int(m[1]), int(m[2]), int(m[3]))
    m = re.search(r"(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{2,4})", t)
    if m:
        annee = int(m[3]) + (2000 if len(m[3]) == 2 else 0)
        return _date(annee, int(m[2]), int(m[1]))
    m = re.search(r"(\d{1,2})(?:er)?\s+([a-zéûè]+)\s+(\d{4})", t)
    if m and m[2] in MOIS:
        return _date(int(m[3]), MOIS[m[2]], int(m[1]))
    return None


def _date(annee: int, mois: int, jour: int) -> date | None:
    try:
        return date(annee, mois, jour)
    except ValueError:
        return None


def format_montant(valeur: Decimal | None) -> str:
    """Affichage à la française : 1 234,50."""
    if valeur is None:
        return "—"
    return f"{arrondir(valeur):,.2f}".replace(",", " ").replace(".", ",")
