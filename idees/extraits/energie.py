"""Étude de la consommation, à partir de relevés de puissance toutes les 5 minutes.

`table` = {secondes: {"compteur": W, "plinthe_salon": W, …}}. Ce qu'on en tire : les kWh par jour et par appareil, la part
d'un appareil sans compteur (thermopompe) par différence, le coût selon le tarif, et une comparaison juste entre deux hivers.
"""
from __future__ import annotations

TROU_MAX_S = 900          # au-delà, on ne prolonge pas une valeur à travers un trou de relevés


def kwh(table: dict[int, dict[str, float]], cle: str) -> float:
    ts = sorted(t for t in table if cle in table[t])
    return sum(max(0.0, table[a][cle]) * (b - a) for a, b in zip(ts, ts[1:]) if b - a <= TROU_MAX_S) / 3_600_000


def estimer_reste(table: dict[int, dict[str, float]], compteur: str, mesures: list[str], base_w: float, eau: str | None = None) -> list[tuple[int, float]]:
    """Puissance de ce qui n'a pas de compteur = compteur − appareils mesurés − consommation de base.
    On saute les moments où le chauffe-eau tourne : il n'est pas lu exactement en même temps que le compteur, et 3 kW de
    décalage noieraient le reste. Médiane de 3 relevés contre les à-coups (bouilloire, micro-ondes)."""
    brut = []
    for t in sorted(table):
        r = table[t]
        if compteur in r and all(m in r for m in mesures) and not (eau and r.get(eau, 0) > 50):
            brut.append((t, r[compteur] - sum(max(0.0, r[m]) for m in mesures) - base_w))
    res = []
    for i, (t, _) in enumerate(brut):
        v = sorted(w for u, w in brut[max(0, i - 1):i + 2] if abs(u - t) <= 600)
        res.append((t, max(0.0, v[(len(v) - 1) // 2])))
    return res


def cout(kwh_jour: float, kwh_pointe: float, tarif: dict) -> float:
    """tarif = {"abonnement": $/jour, "tranche1": $/kWh, "seuil": kWh/jour, "tranche2": $/kWh, "pointe": $/kWh}.
    Les kWh de pointe sont payés à part ; les autres remplissent la première tranche, puis la deuxième."""
    hors = max(0.0, kwh_jour - kwh_pointe)
    t1 = min(hors, tarif["seuil"])
    return round(tarif["abonnement"] + t1 * tarif["tranche1"] + (hors - t1) * tarif["tranche2"] + kwh_pointe * tarif["pointe"], 2)


def reference(jours: list[tuple[float, float]]) -> tuple[float, float]:
    """jours = [(température moyenne, kWh)]. Rend (base, pente) : kWh du jour = base + pente × degrés-jours (sous 18 °C)."""
    x, y = [max(0.0, 18 - t) for t, _ in jours], [k for _, k in jours]
    mx, my = sum(x) / len(x), sum(y) / len(y)
    sxx = sum((a - mx) ** 2 for a in x)
    if len(jours) < 20 or sxx == 0:
        raise ValueError("Il faut au moins 20 jours, avec des températures différentes")
    pente = sum((a - mx) * (b - my) for a, b in zip(x, y)) / sxx
    return my - pente * mx, pente


def ecart(jours: list[tuple[float, float]], base: float, pente: float) -> float:
    """Différence en % avec l'hiver de référence, à température égale (négatif = économie)."""
    attendu = sum(base + pente * max(0.0, 18 - t) for t, _ in jours)
    return round(100 * (sum(k for _, k in jours) - attendu) / attendu, 1)
