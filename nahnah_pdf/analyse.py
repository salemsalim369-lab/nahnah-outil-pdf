"""Analyse d'un PDF lu : type de document, champs, lignes de tableau, puis CALCULS ET CONTRÔLES déterministes (Decimal).
Aucun calcul n'est confié à un modèle d'IA : tout vient de la configuration (config.toml) et du code ci-dessous."""
from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path

from .lecture import Lecture
from .nombres import arrondir, format_montant, lire_date, lire_montant

# ---------------------------------------------------------------- configuration


def charger_config(chemin: Path) -> dict:
    """Lit la configuration (TOML) et vérifie qu'elle est utilisable ; message clair sinon."""
    try:
        with open(chemin, "rb") as f:
            cfg = tomllib.load(f)
    except FileNotFoundError:
        raise SystemExit(f"Configuration introuvable : {chemin}")
    except tomllib.TOMLDecodeError as e:
        raise SystemExit(f"Configuration illisible ({chemin}) : {e}")
    if not cfg.get("types"):
        raise SystemExit("La configuration doit contenir au moins un [[types]] (type de document).")
    for t in cfg["types"]:
        if "id" not in t or "mots_cles" not in t:
            raise SystemExit("Chaque [[types]] doit avoir un « id » et des « mots_cles ».")
        for nom, motif in (t.get("champs") or {}).items():
            try:
                re.compile(motif)
            except re.error as e:
                raise SystemExit(f"Motif invalide pour le champ « {nom} » du type « {t['id']} » : {e}")
    cfg.setdefault("general", {})
    return cfg


# ---------------------------------------------------------------- résultat


@dataclass
class Controle:
    nom: str
    ok: bool
    attendu: str = ""
    trouve: str = ""
    message: str = ""


@dataclass
class Resultat:
    fichier: str
    type_id: str = "inconnu"
    type_libelle: str = "Type non reconnu"
    champs: dict[str, str] = field(default_factory=dict)
    montants: dict[str, Decimal | None] = field(default_factory=dict)
    lignes: list[dict] = field(default_factory=list)  # {"designation": str, "valeurs": {colonne: Decimal | None}}
    controles: list[Controle] = field(default_factory=list)
    avertissements: list[str] = field(default_factory=list)

    @property
    def statut(self) -> str:
        """ok : tout est lu et cohérent ; a_verifier : une incohérence ou un champ manquant ; illisible : rien d'exploitable."""
        if self.type_id == "inconnu" and not self.lignes:
            return "illisible"
        if any(not c.ok for c in self.controles) or self.avertissements:
            return "a_verifier"
        return "ok"


# ---------------------------------------------------------------- extraction


def detecter_type(texte: str, types: list[dict]) -> dict | None:
    bas = texte.lower()
    meilleur, score_max = None, 0
    for t in types:
        if any(x.lower() in bas for x in t.get("mots_exclus", [])):
            continue
        score = sum(1 for m in t["mots_cles"] if m.lower() in bas)
        if score > score_max:
            meilleur, score_max = t, score
    return meilleur


def _extraire_champs(texte: str, cfg_type: dict) -> dict[str, str]:
    champs: dict[str, str] = {}
    for nom, motif in (cfg_type.get("champs") or {}).items():
        m = re.search(motif, texte, re.IGNORECASE | re.MULTILINE)
        if m:
            valeur = (m.group(1) if m.groups() else m.group(0)).strip()
            if valeur:
                champs[nom] = valeur
    return champs


def _correspond(entete: str, alias: list[str]) -> bool:
    e = entete.lower().replace("\n", " ").strip()
    return any(a.lower() in e for a in alias)


def _lignes_depuis_tableaux(tableaux: list[list[list[str]]], en_tetes: dict[str, list[str]]) -> list[dict]:
    """Choisit le tableau dont l'en-tête correspond à la configuration, puis lit ses lignes."""
    for tableau in tableaux:
        for i, ligne in enumerate(tableau[:3]):  # l'en-tête est dans les premières lignes
            colonnes = {nom: j for nom, alias in en_tetes.items() for j, cellule in enumerate(ligne) if _correspond(cellule, alias)}
            if "designation" in colonnes and len(colonnes) >= 2:
                lues = []
                for rang in tableau[i + 1 :]:
                    designation = rang[colonnes["designation"]].strip() if colonnes["designation"] < len(rang) else ""
                    if not designation or re.match(r"(?i)^(sous[- ]?total|total|tva|net à payer|remise)", designation):
                        continue
                    valeurs = {}
                    for nom, j in colonnes.items():
                        if nom != "designation":
                            valeurs[nom] = lire_montant(rang[j]) if j < len(rang) else None
                    if any(v is not None for v in valeurs.values()):
                        lues.append({"designation": designation, "valeurs": valeurs})
                if lues:
                    return lues
    return []


def _lignes_depuis_texte(texte: str, motif: str) -> list[dict]:
    """Repli sans tableau détecté : une expression régulière par ligne (groupes nommés = colonnes)."""
    try:
        regex = re.compile(motif, re.IGNORECASE)
    except re.error:
        return []
    lues = []
    for ligne in texte.splitlines():
        m = regex.search(ligne.strip())
        if m:
            d = m.groupdict()
            designation = (d.pop("designation", "") or "").strip()
            if designation and not re.match(r"(?i)^(sous[- ]?total|total|tva)", designation):
                lues.append({"designation": designation, "valeurs": {k: lire_montant(v) for k, v in d.items()}})
    return lues


# ---------------------------------------------------------------- calculs et contrôles


def _proche(a: Decimal, b: Decimal, tolerance: Decimal) -> bool:
    return abs(a - b) <= tolerance


def _controler(res: Resultat, cfg_type: dict, general: dict) -> None:
    tol = Decimal(str(general.get("tolerance", "0.01")))
    m = res.montants
    actifs = set(cfg_type.get("controles", ["lignes", "somme_ht", "tva", "ttc"]))

    # 1. Chaque ligne : quantité × prix unitaire = total de la ligne
    if "lignes" in actifs:
        for i, l in enumerate(res.lignes, start=1):
            v = l["valeurs"]
            if all(v.get(k) is not None for k in ("quantite", "prix_unitaire", "total")):
                attendu = arrondir(v["quantite"] * v["prix_unitaire"])
                ok = _proche(attendu, v["total"], tol)
                res.controles.append(Controle(f"Ligne {i} : quantité × prix unitaire", ok, format_montant(attendu), format_montant(v["total"]),
                                              "" if ok else f"« {l['designation']} » : le total de la ligne ne correspond pas."))
    # 2. Produits personnalisés (surfaces, volumes, mesures…) : facteurs × facteurs = résultat, ligne par ligne
    for regle in cfg_type.get("produits", []):
        for i, l in enumerate(res.lignes, start=1):
            v = l["valeurs"]
            facteurs = [v.get(f) for f in regle["facteurs"]]
            if None not in facteurs and v.get(regle["resultat"]) is not None:
                attendu = Decimal(1)
                for f in facteurs:
                    attendu *= f
                ok = _proche(arrondir(attendu), v[regle["resultat"]], Decimal(str(regle.get("tolerance", "0.01"))))
                res.controles.append(Controle(f"Ligne {i} : {regle.get('libelle', regle['resultat'])}", ok, format_montant(attendu), format_montant(v[regle["resultat"]]),
                                              "" if ok else f"« {l['designation']} » : valeur incohérente avec ses facteurs."))
    # 3. Somme des lignes = total HT
    somme = sum((l["valeurs"].get("total") or Decimal(0) for l in res.lignes), Decimal(0))
    if "somme_ht" in actifs and res.lignes and m.get("total_ht") is not None:
        ok = _proche(arrondir(somme), m["total_ht"], tol)
        res.controles.append(Controle("Somme des lignes = total HT", ok, format_montant(somme), format_montant(m["total_ht"]),
                                      "" if ok else "La somme des lignes diffère du total HT indiqué."))
    # 4. Sommes par colonne (quantités totales, mesures…) comparées à un champ du document
    for regle in cfg_type.get("sommes", []):
        s = sum((l["valeurs"].get(regle["colonne"]) or Decimal(0) for l in res.lignes), Decimal(0))
        cible = m.get(regle["champ"])
        if cible is not None:
            ok = _proche(s, cible, tol)
            res.controles.append(Controle(regle.get("libelle", f"Somme de {regle['colonne']}"), ok, format_montant(s), format_montant(cible),
                                          "" if ok else "Le total indiqué ne correspond pas à la somme des lignes."))
    # 5. TVA : total HT × taux accepté = montant de TVA
    ht, tva, ttc = m.get("total_ht"), m.get("tva"), m.get("total_ttc")
    taux_acceptes = [Decimal(str(t)) for t in cfg_type.get("taux_tva", general.get("taux_tva", [20, 10, 5.5, 2.1, 0]))]
    if "tva" in actifs and ht is not None and tva is not None:
        trouve = [t for t in taux_acceptes if _proche(arrondir(ht * t / 100), tva, tol)]
        ok = bool(trouve)
        taux_txt = f"{trouve[0].normalize():f} %" if trouve else "aucun taux accepté"
        res.controles.append(Controle("TVA = total HT × taux", ok, " ou ".join(f"{format_montant(arrondir(ht * t / 100))} ({t.normalize():f} %)" for t in taux_acceptes[:3]),
                                      f"{format_montant(tva)} ({taux_txt})", "" if ok else "Le montant de TVA ne correspond à aucun taux accepté (voir « taux_tva » de la configuration)."))
    # 6. TTC = HT + TVA
    if "ttc" in actifs and ht is not None and tva is not None and ttc is not None:
        attendu = arrondir(ht + tva)
        ok = _proche(attendu, ttc, tol)
        res.controles.append(Controle("Total TTC = HT + TVA", ok, format_montant(attendu), format_montant(ttc), "" if ok else "Le total TTC ne correspond pas à HT + TVA."))
    # 7. Champs obligatoires
    for nom in cfg_type.get("obligatoires", []):
        if not (res.champs.get(nom) or m.get(nom) is not None):
            res.avertissements.append(f"Champ obligatoire non trouvé : « {nom} ».")


def analyser(lecture: Lecture, cfg: dict) -> Resultat:
    res = Resultat(fichier=lecture.chemin.name, avertissements=list(lecture.avertissements))
    texte = lecture.texte
    if not texte.strip():
        res.avertissements.append("Aucun texte lisible dans ce PDF.")
        return res
    cfg_type = detecter_type(texte, cfg["types"])
    if cfg_type is None:
        res.avertissements.append("Type de document non reconnu : ajoute un [[types]] à la configuration ou complète ses « mots_cles ».")
        return res
    res.type_id, res.type_libelle = cfg_type["id"], cfg_type.get("libelle", cfg_type["id"])
    res.champs = _extraire_champs(texte, cfg_type)
    for nom in cfg_type.get("montants", ["total_ht", "tva", "total_ttc"]):
        res.montants[nom] = lire_montant(res.champs.get(nom))
        if nom in res.champs and res.montants[nom] is None:
            res.avertissements.append(f"Montant illisible pour « {nom} » : « {res.champs[nom]} ».")
    en_tetes = cfg_type.get("en_tetes") or {
        "designation": ["désignation", "designation", "description", "libellé", "article"],
        "quantite": ["qté", "qte", "quantité", "quantite"],
        "prix_unitaire": ["prix unitaire", "p.u", "pu ht", "prix u"],
        "total": ["total", "montant"],
    }
    res.lignes = _lignes_depuis_tableaux(lecture.tableaux, en_tetes)
    if not res.lignes and cfg_type.get("ligne_regex"):
        res.lignes = _lignes_depuis_texte(texte, cfg_type["ligne_regex"])
    if not res.lignes:
        res.avertissements.append("Aucune ligne de tableau lue : vérifie « en_tetes » ou « ligne_regex » dans la configuration.")
    _controler(res, cfg_type, cfg["general"])
    return res


def date_du_document(res: Resultat):
    return lire_date(res.champs.get("date"))
