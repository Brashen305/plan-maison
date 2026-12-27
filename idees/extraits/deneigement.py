"""Ville de Québec : les feux de déneigement près de la maison sont-ils allumés ?

  python3 deneigement.py LATITUDE LONGITUDE

Données ouvertes de la Ville, lecture seule. Une lecture aux 10 minutes suffit. Autre ville : chercher « déneigement » dans
ses données ouvertes ; seules l'adresse et les noms des champs changent.
"""
from __future__ import annotations

import json
import sys
from urllib.parse import urlencode
from urllib.request import urlopen

URL = "https://services1.arcgis.com/4GCvRJNX6LNyFVQ0/arcgis/rest/services/CI_OPERATION_DENEIGEMENT_VUE_PUBLIC/FeatureServer/0/query"


def actifs(reponse: dict) -> list[dict]:
    """Feux allumés ou programmés. Un statut inconnu compte comme actif : mieux vaut un avis de trop qu'un remorquage."""
    r = []
    for f in reponse.get("features") or []:
        a = f.get("attributes") or {}
        statut = str(a.get("STATUT") or "").strip()
        if statut and statut.lower() not in ("éteint", "eteint", "hors service"):
            r.append({"feu": a.get("STATION_NO"), "statut": statut, "stationnement": a.get("STATIONNEMENT")})
    return r


def lire(lat: float, lon: float, rayon_m: int = 120) -> list[dict]:
    q = {"f": "json", "where": "1=1", "geometry": f"{lon},{lat}", "geometryType": "esriGeometryPoint", "inSR": "4326", "distance": rayon_m,
         "units": "esriSRUnit_Meter", "spatialRel": "esriSpatialRelIntersects", "outFields": "STATION_NO,STATUT,STATIONNEMENT", "returnGeometry": "false"}
    with urlopen(f"{URL}?{urlencode(q)}", timeout=20) as r:
        d = json.load(r)
    if "error" in d:
        raise RuntimeError(d["error"])
    return actifs(d)


if __name__ == "__main__":
    print(lire(float(sys.argv[1]), float(sys.argv[2])) or "Aucun feu actif")
