"""Maison inventée, pour essayer sans Home Assistant (DEMO=1) et pour les tests."""
from __future__ import annotations

import math
import time

T, H, C, L, O, M = "temperature", "humidite", "climate", "lumieres", "ouvertures", "mouvement"
PIECES = {
    "Sous-sol": [("Salle familiale", 0, 0, 18, 14, 19.4, 19.5, 1), ("Bureau", 18, 0, 12, 14, 20.1, 20, 0), ("Atelier", 0, 14, 14, 12, 16.8, 16, 0), ("Mécanique", 14, 14, 16, 12, 18.2, None, 0)],
    "Rez-de-chaussée": [("Salon", 0, 0, 16, 14, 20.6, 19, 1), ("Cuisine", 16, 0, 14, 14, 21.3, 20.5, 1), ("Salle à manger", 0, 14, 12, 12, 20.4, 20.5, 0),
                        ("Entrée", 12, 14, 8, 12, 19.2, 19, 0), ("Salle d'eau", 20, 14, 10, 12, 20.0, None, 0)],
    "Étage": [("Chambre principale", 0, 0, 15, 14, 18.4, 18, 0), ("Chambre bleue", 15, 0, 15, 12, 19.1, 19, 0), ("Chambre verte", 15, 12, 15, 14, 18.8, 19, 1), ("Salle de bain", 0, 14, 15, 12, 21.8, 22, 0)],
}

TP = "climate.thermopompe"      # une unité murale au salon, en plus de la plinthe


def cle(nom: str) -> str:
    from .config import identifiant
    return identifiant(nom, set())


class MaisonDemo:
    demo = True

    def __init__(self):
        self.permis = {"climate": set(), "thermopompes": set(), "lumieres": set()}
        self.mode = "heat"
        self.consignes, self.lampes, self.temps = {}, {}, {}
        for ps in PIECES.values():
            for nom, *_, t, c, a in ps:
                k = cle(nom)
                self.temps[k], self.lampes[f"light.{k}"] = t, bool(a)
                if c is not None:
                    self.consignes[f"climate.{k}"] = float(c)
        self.consignes[TP] = 21.0
        self.t0 = time.time()

    def maison(self) -> dict:
        etages = []
        for nom, ps in PIECES.items():
            l = []
            for n, x, y, w, h, _, c, _a in ps:
                k = cle(n)
                p = {"nom": n, "x": x, "y": y, "l": w, "h": h, T: f"sensor.{k}_temperature", H: f"sensor.{k}_humidite", L: [f"light.{k}"]}
                if c is not None:
                    p[C] = f"climate.{k}"
                if n == "Salon":
                    p["thermopompe"] = TP
                if n in ("Entrée", "Bureau"):
                    p[O] = [f"binary_sensor.porte_{k}"]
                if n in ("Salon", "Cuisine"):
                    p[M] = f"binary_sensor.mouvement_{k}"
                l.append(p)
            if nom == "Rez-de-chaussée":
                l += [{"nom": "Garage", "points": [[30, 6], [44, 6], [44, 26], [30, 26]], T: "sensor.garage_temperature", O: ["cover.garage"]},
                      {"nom": "Terrasse", "x": 0, "y": -9, "l": 30, "h": 9, "hors": True}]
            etages.append({"nom": nom, "pieces": l})
        return {"nom": "Maison de démonstration", "meteo": "weather.maison", "infos": [{"nom": "Consommation", "entite": "sensor.puissance"}], "etages": etages}

    async def etats(self) -> dict:
        r, x = {}, time.time() - self.t0
        def met(i, s, **a): r[i] = {"entity_id": i, "state": str(s), "attributes": a}
        for ps in PIECES.values():
            for n, *_ in ps:
                k = cle(n)
                t = round(self.temps[k] + .2 * math.sin(x / 300 + len(k)), 1)
                met(f"sensor.{k}_temperature", t, device_class="temperature", unit_of_measurement="°C", friendly_name=f"{n} température")
                met(f"sensor.{k}_humidite", 34 + len(k) % 9, device_class="humidity", unit_of_measurement="%", friendly_name=f"{n} humidité")
                met(f"light.{k}", "on" if self.lampes[f"light.{k}"] else "off", friendly_name=n)
                if (c := self.consignes.get(f"climate.{k}")) is not None:
                    met(f"climate.{k}", "heat", temperature=c, current_temperature=t, min_temp=5, max_temp=30, target_temp_step=.5,
                        hvac_action="heating" if t < c - .1 else "idle", friendly_name=f"Thermostat {n}")
        t, c = r["sensor.salon_temperature"]["state"], self.consignes[TP]
        action = {"heat": "heating" if float(t) < c else "idle", "cool": "cooling" if float(t) > c else "idle", "off": "off", "dry": "drying", "fan_only": "fan"}[self.mode]
        met(TP, self.mode, temperature=c, current_temperature=round(float(t) + 1.2, 1), min_temp=16, max_temp=30, target_temp_step=.5, hvac_action=action,
            hvac_modes=["off", "heat", "cool", "dry", "fan_only"], friendly_name="Thermopompe")
        met("sensor.garage_temperature", 4.2, device_class="temperature", friendly_name="Garage température")
        met("cover.garage", "closed", device_class="garage", friendly_name="Porte de garage")
        met("binary_sensor.porte_entree", "on", device_class="door", friendly_name="Porte d'entrée")
        met("binary_sensor.porte_bureau", "off", device_class="window", friendly_name="Fenêtre du bureau")
        met("binary_sensor.mouvement_salon", "on", device_class="motion", friendly_name="Mouvement salon")
        met("binary_sensor.mouvement_cuisine", "off", device_class="motion", friendly_name="Mouvement cuisine")
        met("weather.maison", "snowy", temperature=-6.0, friendly_name="Maison")
        met("sensor.puissance", 2340, unit_of_measurement="W", friendly_name="Puissance")
        met("lock.entree", "locked", friendly_name="Serrure")
        return r

    async def zones(self) -> dict:
        r = {"etages": [], "zones": [], "appareils": [], "entites": []}
        for n, (nom, ps) in enumerate(PIECES.items()):
            r["etages"].append({"floor_id": cle(nom), "name": nom, "level": n - 1})
            for p in ps:
                r["zones"].append({"area_id": cle(p[0]), "name": p[0], "floor_id": cle(nom)})
        for i in await self.etats():
            k = i.split(".")[1].replace("_temperature", "").replace("_humidite", "").replace("porte_", "").replace("mouvement_", "")
            k = "salon" if i == TP else k
            r["entites"].append({"entity_id": i, "area_id": k, "device_id": None})
        return r

    async def regler(self, thermostat: str, consigne: float) -> None:
        from .ha import ErreurHA
        if thermostat not in self.permis["climate"]:
            raise ErreurHA("Commande refusée : ce thermostat n'est pas sur le plan")
        self.consignes[thermostat] = consigne

    async def changer_mode(self, thermopompe: str, mode: str) -> None:
        from .ha import ErreurHA
        if thermopompe not in self.permis["thermopompes"]:
            raise ErreurHA("Commande refusée : cette thermopompe n'est pas sur le plan")
        self.mode = mode

    async def allumer(self, lumiere: str, allume: bool) -> None:
        from .ha import ErreurHA
        if lumiere not in self.permis["lumieres"]:
            raise ErreurHA("Commande refusée : cette lumière n'est pas sur le plan")
        self.lampes[lumiere] = allume

    async def fermer(self) -> None:
        pass
