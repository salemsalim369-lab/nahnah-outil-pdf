"""Commandes : « analyser » (lit, calcule, vérifie, écrit un rapport) puis « ranger » (copie les fichiers APRÈS ta validation)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .analyse import analyser, charger_config
from .lecture import lire_pdf
from .rangement import copier, dossier_relatif, noter_au_registre
from .rapport import ecrire_html, ecrire_json, vers_dict

CONFIG_PAR_DEFAUT = Path("config.toml")


def _pdfs(chemin: Path) -> list[Path]:
    if chemin.is_file():
        return [chemin]
    return sorted(p for p in chemin.rglob("*") if p.suffix.lower() == ".pdf")


def commande_analyser(a) -> int:
    cfg = charger_config(Path(a.config))
    sortie = Path(a.sortie)
    sortie.mkdir(parents=True, exist_ok=True)
    fichiers = _pdfs(Path(a.chemin))
    if not fichiers:
        print("Aucun PDF trouvé.")
        return 1
    ocr = cfg["general"].get("ocr", True) and not a.sans_ocr
    entrees = []
    for p in fichiers:
        lecture = lire_pdf(p, ocr=ocr, langue_ocr=cfg["general"].get("ocr_langue", "fra"))
        res = analyser(lecture, cfg)
        entree = vers_dict(res, p, "")
        entree["destination_proposee"] = (dossier_relatif(entree, cfg) / p.name).as_posix()
        entrees.append(entree)
        print(f"[{res.statut:>10}] {p.name} → {res.type_libelle}")
        for c in res.controles:
            if not c.ok:
                print(f"             ✖ {c.nom} : attendu {c.attendu}, lu {c.trouve}")
        for w in res.avertissements:
            print(f"             ⚠ {w}")
    ecrire_json(entrees, sortie)
    html = ecrire_html(entrees, sortie)
    print(f"\nRapport à relire : {html.resolve()}\nRien n'a été déplacé ni supprimé. Étape suivante : ranger {sortie / 'rapport.json'}")
    return 0


def commande_ranger(a) -> int:
    cfg = charger_config(Path(a.config))
    rapport = json.loads(Path(a.rapport).read_text(encoding="utf-8"))
    racine = Path(a.destination)
    copies = 0
    for e in rapport["documents"]:
        source = Path(e["chemin"])
        if not source.exists():
            print(f"Ignoré (fichier d'origine introuvable) : {source}")
            continue
        relatif = dossier_relatif(e, cfg)  # recalculé : tes corrections dans rapport.json sont prises en compte
        print(f"\n{e['fichier']} [{e['statut']}] → {racine / relatif}")
        if e["statut"] == "ok" and a.oui_coherents:
            reponse = "o"
        elif a.non_interactif:
            reponse = "n"
        else:
            reponse = input("Copier ce fichier dans ce dossier ? (o = oui, n = non, q = quitter) : ").strip().lower()
        if reponse == "q":
            break
        if reponse in ("o", "oui", "y"):
            cible = copier(source, racine, relatif)
            noter_au_registre(racine, e, cible)
            copies += 1
            print(f"  ✔ copié : {cible}")
        else:
            print("  — laissé de côté")
    print(f"\n{copies} fichier(s) copié(s). Les fichiers d'origine n'ont pas été touchés.")
    return 0


def principal(argv: list[str] | None = None) -> int:
    # Console Windows : forcer l'UTF-8 pour afficher accents, flèches et symboles sans erreur
    for flux in (sys.stdout, sys.stderr):
        if hasattr(flux, "reconfigure"):
            flux.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(prog="nahnah_pdf", description="NAHNAH Outil PDF : lit, calcule, vérifie et range tes PDF (relecture avant tout enregistrement).")
    sp = p.add_subparsers(dest="commande", required=True)
    a = sp.add_parser("analyser", help="lit les PDF, fait les calculs et écrit un rapport de relecture (rien n'est déplacé)")
    a.add_argument("chemin", help="un PDF ou un dossier de PDF")
    a.add_argument("--config", default=str(CONFIG_PAR_DEFAUT))
    a.add_argument("--sortie", default="sorties")
    a.add_argument("--sans-ocr", action="store_true", help="ne pas essayer de lire les PDF scannés")
    a.set_defaults(fonction=commande_analyser)
    r = sp.add_parser("ranger", help="copie les fichiers dans leurs dossiers, un par un, après ta validation")
    r.add_argument("rapport", help="le fichier rapport.json produit par « analyser »")
    r.add_argument("--config", default=str(CONFIG_PAR_DEFAUT))
    r.add_argument("--destination", default="Classement")
    r.add_argument("--oui-coherents", action="store_true", help="copier sans demander les documents au statut « cohérent » (les autres sont toujours demandés)")
    r.add_argument("--non-interactif", action="store_true", help="ne rien copier de ce qui demande ta confirmation")
    r.set_defaults(fonction=commande_ranger)
    args = p.parse_args(argv)
    return args.fonction(args)


if __name__ == "__main__":
    sys.exit(principal())
