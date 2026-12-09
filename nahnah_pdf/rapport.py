"""Rapport de relecture : rapport.html (à lire dans le navigateur) et rapport.json (modifiable avant le rangement)."""
from __future__ import annotations

import json
from datetime import datetime
from decimal import Decimal
from html import escape
from pathlib import Path

from .analyse import Resultat
from .nombres import format_montant

LIBELLES_STATUT = {"ok": ("✔ Cohérent", "#1a7f37"), "a_verifier": ("⚠ À vérifier", "#b35900"), "illisible": ("✖ Illisible", "#b42318")}


def vers_dict(res: Resultat, chemin: Path, destination: str) -> dict:
    """Forme enregistrée dans rapport.json (montants en texte : aucun arrondi caché)."""
    return {
        "fichier": res.fichier,
        "chemin": str(chemin.resolve()),
        "type_id": res.type_id,
        "type_libelle": res.type_libelle,
        "statut": res.statut,
        "champs": res.champs,
        "montants": {k: (str(v) if v is not None else None) for k, v in res.montants.items()},
        "lignes": [{"designation": l["designation"], "valeurs": {k: (str(v) if v is not None else None) for k, v in l["valeurs"].items()}} for l in res.lignes],
        "controles": [c.__dict__ for c in res.controles],
        "avertissements": res.avertissements,
        "destination_proposee": destination,
        "valide": False,  # passe à true seulement quand tu acceptes le rangement
    }


def ecrire_json(entrees: list[dict], sortie: Path) -> Path:
    chemin = sortie / "rapport.json"
    chemin.write_text(json.dumps({"cree_le": datetime.now().isoformat(timespec="seconds"), "documents": entrees}, ensure_ascii=False, indent=2), encoding="utf-8")
    return chemin


def _montant(v) -> str:
    return format_montant(Decimal(v)) if v not in (None, "") else "—"


def ecrire_html(entrees: list[dict], sortie: Path) -> Path:
    cartes = []
    for e in entrees:
        texte, couleur = LIBELLES_STATUT[e["statut"]]
        lignes = ""
        if e["lignes"]:
            colonnes = list(e["lignes"][0]["valeurs"].keys())
            lignes = "<table><tr><th>Désignation</th>" + "".join(f"<th>{escape(c)}</th>" for c in colonnes) + "</tr>"
            for l in e["lignes"]:
                lignes += f"<tr><td>{escape(l['designation'])}</td>" + "".join(f"<td class='n'>{_montant(l['valeurs'].get(c))}</td>" for c in colonnes) + "</tr>"
            lignes += "</table>"
        champs = "".join(f"<li><b>{escape(k)}</b> : {escape(v)}</li>" for k, v in e["champs"].items()) or "<li>Aucun champ lu.</li>"
        controles = "".join(
            f"<li class='{'ok' if c['ok'] else 'ko'}'>{'✔' if c['ok'] else '✖'} {escape(c['nom'])}"
            + (f" — attendu {escape(c['attendu'])}, lu {escape(c['trouve'])}" if c["attendu"] else "")
            + (f"<br><small>{escape(c['message'])}</small>" if c["message"] else "")
            + "</li>"
            for c in e["controles"]
        ) or "<li>Aucun contrôle possible.</li>"
        avert = "".join(f"<li>⚠ {escape(a)}</li>" for a in e["avertissements"])
        cartes.append(
            f"<section><h2>{escape(e['fichier'])} <span style='color:{couleur}'>{texte}</span></h2>"
            f"<p>Type : <b>{escape(e['type_libelle'])}</b> · Rangement proposé : <code>{escape(e['destination_proposee'])}</code></p>"
            f"<h3>Champs lus</h3><ul>{champs}</ul>{lignes}"
            f"<p>HT {_montant(e['montants'].get('total_ht'))} · TVA {_montant(e['montants'].get('tva'))} · TTC {_montant(e['montants'].get('total_ttc'))}</p>"
            f"<h3>Contrôles de cohérence</h3><ul>{controles}</ul>" + (f"<ul class='av'>{avert}</ul>" if avert else "") + "</section>"
        )
    page = (
        "<!doctype html><html lang='fr'><meta charset='utf-8'><title>Rapport de relecture — NAHNAH Outil PDF</title>"
        "<style>body{font:16px system-ui,sans-serif;max-width:900px;margin:2rem auto;padding:0 1rem;color:#1b1b1b}section{border:1px solid #ccc;border-radius:12px;padding:1rem 1.2rem;margin:1.2rem 0}"
        "table{border-collapse:collapse;width:100%;margin:.6rem 0}th,td{border:1px solid #ddd;padding:.3rem .5rem;text-align:left}td.n{text-align:right}.ok{color:#1a7f37}.ko{color:#b42318}.av{color:#b35900}"
        "h2{font-size:1.15rem}h3{font-size:1rem;margin-bottom:.2rem}code{background:#f2f2f2;padding:.1rem .3rem;border-radius:4px}</style>"
        "<h1>Rapport de relecture</h1><p>Rien n'a été déplacé, supprimé ni envoyé. Relis chaque document, corrige si besoin le fichier <code>rapport.json</code>, "
        "puis lance la commande <code>ranger</code> pour copier les fichiers dans leurs dossiers.</p>" + "".join(cartes) + "</html>"
    )
    chemin = sortie / "rapport.html"
    chemin.write_text(page, encoding="utf-8")
    return chemin
