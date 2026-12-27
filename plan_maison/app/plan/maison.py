"""La maison : relit Home Assistant toutes les 10 secondes, prépare ce que les pages affichent, passe les commandes."""
from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import secrets
import time
from datetime import datetime
from pathlib import Path

from . import VERSION, config
from .ha import MODES, ErreurHA

log = logging.getLogger("plan")
CYCLE_S = 10
CLIM = (18.0, 30.0)      # bornes des consignes en climatisation ; celles du plan servent au chauffage
JOURS = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")
MOIS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre")
CIEL = {"sunny": ("soleil", "Ensoleillé"), "clear-night": ("lune", "Clair"), "partlycloudy": ("eclaircies", "Éclaircies"), "cloudy": ("nuage", "Nuageux"),
        "rainy": ("pluie", "Pluie"), "pouring": ("pluie", "Forte pluie"), "snowy": ("neige", "Neige"), "snowy-rainy": ("melange", "Neige et pluie"),
        "lightning": ("orage", "Orage"), "lightning-rainy": ("orage", "Orage"), "fog": ("brouillard", "Brouillard"), "hail": ("neige", "Grêle"),
        "windy": ("vent", "Venteux"), "windy-variant": ("vent", "Venteux")}

NOMS_MODES = {"off": "Arrêt", "heat": "Chauffage", "cool": "Climatisation", "heat_cool": "Chaud et froid", "auto": "Auto", "dry": "Déshumidification", "fan_only": "Ventilation"}


def nombre(v) -> float | None:
    try:
        x = float(v)
        return x if x == x and abs(x) != float("inf") else None
    except (TypeError, ValueError):
        return None


class Maison:
    def __init__(self, source, dossier: Path):
        self.source, self.dossier = source, dossier
        self.fichier = dossier / "maison.yaml"
        self.cfg: dict | None = None
        self.erreur_config: str | None = None
        self.etats: dict[str, dict] = {}
        self.lu, self.erreur = 0.0, None
        self._ecrans = dossier / "ecrans.json"
        self._demandes: dict[str, dict] = {}
        self.charger()

    # ------------------------------------------------------------ configuration
    def charger(self) -> None:
        self.cfg = None
        if self.source.demo and not self.fichier.exists():
            config.ecrire(self.fichier, config.verifier(self.source.maison()))
        if self.fichier.exists():
            try:
                self.cfg, self.erreur_config = config.lire(self.fichier), None
            except config.ErreurConfig as e:
                self.erreur_config = str(e)
        self.source.permis = config.entites(self.cfg) if self.cfg else {"climate": set(), "thermopompes": set(), "lumieres": set()}

    def configurer(self, d: dict) -> None:
        config.ecrire(self.fichier, config.verifier(d))
        self.charger()

    async def proposer(self) -> dict:
        await self.relire()
        return config.proposer(await self.source.zones(), self.etats)

    def choix(self) -> dict:
        """Entités à offrir dans l'éditeur, par usage."""
        def l(domaines, genres=None):
            r = [{"id": i, "nom": (e.get("attributes") or {}).get("friendly_name") or i} for i, e in self.etats.items()
                 if i.split(".")[0] in domaines and (genres is None or (e.get("attributes") or {}).get("device_class") in genres)]
            return sorted(r, key=lambda x: x["nom"].lower())
        return {"temperature": l(("sensor",), ("temperature",)), "humidite": l(("sensor",), ("humidity",)), "climate": l(("climate",)), "thermopompe": l(("climate",)),
                "lumieres": l(("light", "switch")), "ouvertures": l(("binary_sensor",), ("door", "window", "opening", "garage_door")) + l(("cover",)),
                "mouvement": l(("binary_sensor",), ("motion", "occupancy", "presence")), "meteo": l(("weather",))}

    # ------------------------------------------------------------ lecture
    async def relire(self) -> None:
        try:
            self.etats, self.lu, self.erreur = await self.source.etats(), time.time(), None
        except ErreurHA as e:
            if self.erreur != str(e):
                log.warning("%s", e)
            self.erreur = str(e)

    async def boucle(self) -> None:
        while True:
            await self.relire()
            await asyncio.sleep(CYCLE_S)

    def _v(self, entite: str | None):
        e = self.etats.get(entite or "")
        return None if e is None or e["state"] in ("unknown", "unavailable") else e

    def _appareil(self, entite: str) -> dict:
        """Un thermostat ou une thermopompe : sa consigne, son état et les bornes à respecter."""
        c = self._v(entite)
        a = (c or {}).get("attributes") or {}
        mode, consigne = (c or {}).get("state"), nombre(a.get("temperature"))
        mn, mx = CLIM if mode == "cool" else (self.cfg["limites"]["min"], self.cfg["limites"]["max"])
        return {"consigne": consigne, "mode": mode, "action": a.get("hvac_action"),
                "min": max(mn, nombre(a.get("min_temp")) or mn), "max": min(mx, nombre(a.get("max_temp")) or mx), "pas": max(.5, nombre(a.get("target_temp_step")) or .5),
                "reglable": bool(self.cfg["commandes"] and c and mode not in ("off", "dry", "fan_only") and consigne is not None)}

    def _piece(self, p: dict) -> dict:
        t = nombre((self._v(p.get("temperature")) or {}).get("state"))
        r = {k: p[k] for k in ("id", "nom", "x", "y", "l", "h", "points", "hors") if k in p}
        r["temp"] = t if t is not None else next((x for k in ("climate", "thermopompe") if (x := nombre(((self._v(p.get(k)) or {}).get("attributes") or {}).get("current_temperature"))) is not None), None)
        r["hum"] = nombre((self._v(p.get("humidite")) or {}).get("state"))
        r["mesure"] = bool(p.get("temperature") or p.get("climate") or p.get("thermopompe"))
        if p.get("climate"):
            r["thermostat"] = self._appareil(p["climate"])
        if p.get("thermopompe"):
            tp = self._v(p["thermopompe"])
            r["thermopompe"] = self._appareil(p["thermopompe"]) | {"modes": [m for m in MODES if m in ((tp or {}).get("attributes") or {}).get("hvac_modes", [])] if tp and self.cfg["commandes"] else []}
        # ce que le plan résume : l'appareil qui travaille, sinon la thermopompe allumée, sinon le thermostat
        l = [r[k] for k in ("thermopompe", "thermostat") if k in r]
        actifs = [x for x in l if x["action"] in ("heating", "cooling")]
        r["activite"] = {"heating": "chauffe", "cooling": "climatise"}[actifs[0]["action"]] if actifs else None
        r["vise"] = next((x["consigne"] for x in actifs + l if x["consigne"] is not None and x["mode"] not in ("off", "dry", "fan_only")), None)
        if p.get("lumieres"):
            r["lumieres"] = [{"id": i, "nom": ((self.etats.get(i) or {}).get("attributes") or {}).get("friendly_name") or i,
                              "allume": None if self._v(i) is None else self._v(i)["state"] == "on"} for i in p["lumieres"]]
        r["ouvert"] = any((self._v(i) or {}).get("state") in ("on", "open", "opening") for i in p.get("ouvertures", []))
        r["mouvement"] = (self._v(p.get("mouvement")) or {}).get("state") == "on"
        return r

    def vue(self) -> dict:
        t = datetime.now().astimezone()
        base = {"version": VERSION, "ts": time.time(), "minutes": t.hour * 60 + t.minute, "demo": self.source.demo,
                "date": f"{JOURS[t.weekday()]} {'1er' if t.day == 1 else t.day} {MOIS[t.month - 1]}",
                "ha_ok": self.erreur is None and self.lu > 0, "erreur": self.erreur, "age_s": round(time.time() - self.lu) if self.lu else None}
        if not self.cfg:
            return base | {"configuree": False, "erreur_config": self.erreur_config}
        m = self._v(self.cfg.get("meteo"))
        ext = nombre((self._v(self.cfg.get("exterieur")) or {}).get("state"))
        if ext is None and m:
            ext = nombre((m.get("attributes") or {}).get("temperature"))
        icone, ciel = CIEL.get(m["state"], ("", "")) if m else ("", "")
        infos = []
        for i in self.cfg["infos"]:
            e = self._v(i["entite"])
            if e is None:
                v = "–"
            elif i["entite"].startswith("binary_sensor."):
                v = "oui" if e["state"] == "on" else "non"
            else:
                u = (e.get("attributes") or {}).get("unit_of_measurement") or ""
                x = nombre(e["state"])
                v = (f"{x:.0f}" if x is not None and abs(x) >= 100 else f"{x:.1f}".replace(".", ",") if x is not None else e["state"]) + (f" {u}" if u else "")
            infos.append({"nom": i["nom"], "valeur": v})
        return base | {"configuree": True, "nom": self.cfg["nom"], "exterieur": ext, "icone": icone, "ciel": ciel, "infos": infos, "commandes": self.cfg["commandes"],
                       "etages": [{"id": e["id"], "nom": e["nom"], "pieces": [self._piece(p) for p in e["pieces"]]} for e in self.cfg["etages"]]}

    # ------------------------------------------------------------ commandes
    async def agir(self, d: dict) -> str:
        if not self.cfg or not self.cfg["commandes"]:
            raise config.ErreurConfig("Les commandes sont désactivées dans la configuration")
        p = next((p for e in self.cfg["etages"] for p in e["pieces"] if p["id"] == d["piece"]), None)
        if p is None:
            raise config.ErreurConfig("Pièce inconnue")
        if d["action"] == "consigne":
            quoi = d.get("appareil") or ("thermostat" if p.get("climate") else "thermopompe")
            v, vue = nombre(d["valeur"]), self._piece(p).get(quoi) if quoi in ("thermostat", "thermopompe") else None
            if v is None or not vue or not vue["reglable"]:
                raise config.ErreurConfig("Cette pièce ne se règle pas en ce moment")
            v = round(min(vue["max"], max(vue["min"], v)) * 2) / 2
            await self.source.regler(p["climate" if quoi == "thermostat" else "thermopompe"], v)
            dit = f"{p['nom']}{', thermopompe' if quoi == 'thermopompe' else ''} : {v:.1f}°".replace(".", ",")
        elif d["action"] == "mode":
            if d["valeur"] not in self._piece(p).get("thermopompe", {}).get("modes", []):
                raise config.ErreurConfig("Ce mode n'existe pas sur cette thermopompe")
            await self.source.changer_mode(p["thermopompe"], d["valeur"])
            dit = f"{p['nom']}, thermopompe : {NOMS_MODES[d['valeur']].lower()}"
        elif d["action"] == "lumiere":
            cibles = [i for i in p.get("lumieres", []) if d.get("lumiere") in (None, i)]
            if not cibles:
                raise config.ErreurConfig("Aucune lumière à commander ici")
            allume = d["valeur"] is True
            for i in cibles:
                await self.source.allumer(i, allume)
            dit = f"{p['nom']} : lumière {'allumée' if allume else 'éteinte'}"
        else:
            raise config.ErreurConfig("Action inconnue")
        await asyncio.sleep(0 if self.source.demo else .8)      # le temps que l'appareil réponde
        await self.relire()
        return dit

    # ------------------------------------------------------------ écrans reliés par un code (liseuse)
    def ecrans(self) -> list[dict]:
        try:
            return json.loads(self._ecrans.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []

    def _garder(self, l: list[dict]) -> None:
        self.dossier.mkdir(parents=True, exist_ok=True)
        self._ecrans.write_text(json.dumps(l, ensure_ascii=False, indent=1), encoding="utf-8")
        self._ecrans.chmod(0o600)

    def demander(self) -> dict:
        t = time.time()
        self._demandes = {k: v for k, v in self._demandes.items() if v["fin"] > t}
        if len(self._demandes) >= 5:
            raise config.ErreurConfig("Trop de demandes : attendre quelques minutes")
        dem, code = secrets.token_urlsafe(24), f"{secrets.randbelow(10**6):06d}"
        self._demandes[dem] = {"code": code, "fin": t + 600, "ok": False}
        return {"demande": dem, "code": code}

    def approuver(self, code: str) -> None:
        for d in self._demandes.values():
            if d["fin"] > time.time() and secrets.compare_digest(d["code"], "".join(c for c in str(code) if c.isdigit())):
                d["ok"] = True
                return
        raise config.ErreurConfig("Code inconnu ou expiré")

    def retirer_demande(self, demande: str) -> tuple[str, str | None]:
        d = self._demandes.get(demande)
        if not d or d["fin"] < time.time():
            return "expire", None
        if not d["ok"]:
            return "attente", None
        del self._demandes[demande]
        jeton = secrets.token_urlsafe(32)
        self._garder(self.ecrans() + [{"id": secrets.token_hex(4), "cle": hashlib.sha256(jeton.encode()).hexdigest(), "depuis": int(time.time())}])
        return "ok", jeton

    def ecran_valide(self, jeton: str) -> bool:
        cle = hashlib.sha256(jeton.encode()).hexdigest()
        return bool(jeton) and any(secrets.compare_digest(e["cle"], cle) for e in self.ecrans())

    def oublier(self, i: str) -> None:
        self._garder([e for e in self.ecrans() if e["id"] != i])
