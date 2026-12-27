"""maison.yaml : les étages, les pièces et les entités de Home Assistant. Lecture, vérification, première proposition."""
from __future__ import annotations

import os
import re
import unicodedata
from pathlib import Path

import yaml


class ErreurConfig(ValueError):
    pass


DOMAINES = {"temperature": ("sensor",), "humidite": ("sensor",), "climate": ("climate",), "thermopompe": ("climate",),
            "lumieres": ("light", "switch"), "ouvertures": ("binary_sensor", "cover"), "mouvement": ("binary_sensor",)}
LISTES = ("lumieres", "ouvertures")
ENTITE = re.compile(r"^[a-z_]+\.[a-z0-9_]+$")


def identifiant(nom: str, pris: set[str]) -> str:
    base = unicodedata.normalize("NFKD", nom).encode("ascii", "ignore").decode().lower()
    base = re.sub(r"[^a-z0-9]+", "_", base).strip("_") or "piece"
    i, n = base, 2
    while i in pris:
        i, n = f"{base}_{n}", n + 1
    pris.add(i)
    return i


def _nombre(v, ou: str, mn: float, mx: float) -> float:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not mn <= v <= mx:
        raise ErreurConfig(f"{ou} : un nombre entre {mn:g} et {mx:g} est attendu")
    return round(float(v), 2)


def _texte(v, ou: str, n: int = 40) -> str:
    v = str(v or "").strip()
    if not v or len(v) > n:
        raise ErreurConfig(f"{ou} : un nom de 1 à {n} caractères est attendu")
    return v


def _entite(v, domaines: tuple[str, ...], ou: str) -> str:
    if not isinstance(v, str) or not ENTITE.match(v) or v.split(".")[0] not in domaines:
        raise ErreurConfig(f"{ou} : « {v} » n'est pas une entité {' ou '.join(domaines)}")
    return v


def _piece(p, etage: str, pris: set[str]) -> dict:
    if not isinstance(p, dict):
        raise ErreurConfig(f"{etage} : chaque pièce est un bloc avec nom, x, y, l, h")
    nom = _texte(p.get("nom"), f"{etage}, pièce")
    ou = f"{etage}, {nom}"
    i = str(p.get("id") or "")
    if not re.fullmatch(r"[a-z0-9_]{1,50}", i) or i in pris:
        i = identifiant(nom, pris)
    pris.add(i)
    r = {"id": i, "nom": nom}
    if p.get("points"):
        pts = p["points"]
        if not isinstance(pts, list) or not 3 <= len(pts) <= 24 or any(not isinstance(q, (list, tuple)) or len(q) != 2 for q in pts):
            raise ErreurConfig(f"{ou} : points = de 3 à 24 coins [x, y]")
        r["points"] = [[_nombre(q[0], ou, -500, 500), _nombre(q[1], ou, -500, 500)] for q in pts]
    else:
        r |= {"x": _nombre(p.get("x"), f"{ou}, x", -500, 500), "y": _nombre(p.get("y"), f"{ou}, y", -500, 500),
              "l": _nombre(p.get("l"), f"{ou}, largeur l", .5, 500), "h": _nombre(p.get("h"), f"{ou}, hauteur h", .5, 500)}
    if p.get("hors"):
        r["hors"] = True
    for cle, dom in DOMAINES.items():
        v = p.get(cle)
        if not v:
            continue
        r[cle] = [_entite(e, dom, f"{ou}, {cle}") for e in ([v] if isinstance(v, str) else v)] if cle in LISTES else _entite(v, dom, f"{ou}, {cle}")
    return r


def verifier(d) -> dict:
    """Rend une configuration complète et sûre, ou explique ce qui cloche."""
    if not isinstance(d, dict):
        raise ErreurConfig("maison.yaml est vide ou illisible")
    r = {"nom": _texte(d.get("nom") or "Maison", "nom"), "commandes": d.get("commandes", True) is True}
    lim = d.get("limites") or {}
    r["limites"] = {"min": _nombre(lim.get("min", 10), "limites, min", 5, 30), "max": _nombre(lim.get("max", 25), "limites, max", 5, 30)}
    if r["limites"]["min"] >= r["limites"]["max"]:
        raise ErreurConfig("limites : min doit être plus petit que max")
    if d.get("meteo"):
        r["meteo"] = _entite(d["meteo"], ("weather",), "meteo")
    if d.get("exterieur"):
        r["exterieur"] = _entite(d["exterieur"], ("sensor",), "exterieur")
    r["infos"] = [{"nom": _texte(i.get("nom"), "infos"), "entite": _entite(i.get("entite"), ("sensor", "binary_sensor"), "infos")}
                  for i in (d.get("infos") or [])[:6]]
    pris_e, pris_p, etages = set(), set(), []
    for e in d.get("etages") or []:
        nom = _texte(e.get("nom"), "étage")
        i = str(e.get("id") or "")
        if not re.fullmatch(r"[a-z0-9_]{1,50}", i) or i in pris_e:
            i = identifiant(nom, pris_e)
        pris_e.add(i)
        etages.append({"id": i, "nom": nom, "pieces": [_piece(p, nom, pris_p) for p in e.get("pieces") or []]})
    if not etages:
        raise ErreurConfig("Il faut au moins un étage")
    r["etages"] = etages
    return r


def lire(fichier: Path) -> dict:
    try:
        return verifier(yaml.safe_load(fichier.read_text(encoding="utf-8")))
    except yaml.YAMLError as e:
        m = getattr(e, "problem_mark", None)
        raise ErreurConfig(f"maison.yaml illisible{f', ligne {m.line + 1}' if m else ''}") from e


def ecrire(fichier: Path, cfg: dict) -> None:
    """Remplace le fichier d'un coup et garde la version précédente (maison.yaml.avant)."""
    fichier.parent.mkdir(parents=True, exist_ok=True)
    if fichier.exists():
        fichier.with_name(fichier.name + ".avant").write_bytes(fichier.read_bytes())
    tmp = fichier.with_name(fichier.name + ".tmp")
    tmp.write_text("# Plan de la maison. Se modifie aussi à la souris : bouton « Modifier le plan ».\n"
                   + yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False, width=140), encoding="utf-8")
    os.replace(tmp, fichier)


def entites(cfg: dict) -> dict[str, set[str]]:
    """Ce que l'application a le droit de commander : rien d'autre que ce qui est sur le plan."""
    ps = [p for e in cfg["etages"] for p in e["pieces"]]
    tp = {p["thermopompe"] for p in ps if p.get("thermopompe")}
    return {"climate": tp | {p["climate"] for p in ps if p.get("climate")}, "thermopompes": tp, "lumieres": {x for p in ps for x in p.get("lumieres", [])}}


def proposer(zones: dict, etats: dict) -> dict:
    """Premier plan depuis les étages et zones de Home Assistant : pièces en grille, à déplacer ensuite à la souris."""
    par_zone: dict[str, list[str]] = {}
    appareil = {a["id"]: a.get("area_id") for a in zones.get("appareils", [])}
    for e in zones.get("entites", []):
        z = e.get("area_id") or appareil.get(e.get("device_id"))
        if z and not e.get("disabled_by") and not e.get("hidden_by") and not e.get("entity_category") and e["entity_id"] in etats:
            par_zone.setdefault(z, []).append(e["entity_id"])

    def genre(i):
        return (etats[i].get("attributes") or {}).get("device_class")

    def refroidit(i):
        return bool({"cool", "heat_cool"} & set((etats[i].get("attributes") or {}).get("hvac_modes") or []))

    etages = [{"nom": f["name"], "cle": f["floor_id"], "niveau": f.get("level") or 0} for f in zones.get("etages", [])]
    etages.sort(key=lambda f: f["niveau"])
    etages.append({"nom": "À placer" if etages else "Maison", "cle": None, "niveau": 99})
    r = []
    for f in etages:
        pieces = []
        for z in (z for z in zones.get("zones", []) if z.get("floor_id") == f["cle"]):
            ids = sorted(par_zone.get(z["area_id"], []))
            n = len(pieces)
            p = {"nom": z["name"][:40], "x": (n % 3) * 12, "y": (n // 3) * 10, "l": 12, "h": 10}
            for cle, choix in (("temperature", [i for i in ids if i.startswith("sensor.") and genre(i) == "temperature"]),
                               ("humidite", [i for i in ids if i.startswith("sensor.") and genre(i) == "humidity"]),
                               ("climate", [i for i in ids if i.startswith("climate.") and not refroidit(i)]),
                               ("thermopompe", [i for i in ids if i.startswith("climate.") and refroidit(i)]),
                               ("mouvement", [i for i in ids if i.startswith("binary_sensor.") and genre(i) in ("motion", "occupancy", "presence")])):
                if choix:
                    p[cle] = choix[0]
            p["lumieres"] = [i for i in ids if i.startswith("light.")]
            p["ouvertures"] = [i for i in ids if i.startswith("binary_sensor.") and genre(i) in ("door", "window", "opening", "garage_door")]
            pieces.append(p)
        if pieces:
            r.append({"nom": f["nom"][:40], "pieces": pieces})
    d = {"nom": "Maison", "etages": r or [{"nom": "Rez-de-chaussée", "pieces": []}]}
    meteo = sorted(i for i in etats if i.startswith("weather."))
    if meteo:
        d["meteo"] = meteo[0]
    return verifier(d)
