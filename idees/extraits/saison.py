"""Saison : chauffage, entre-saison ou climatisation, sans aller-retour.

La saison se décide sur la moyenne extérieure des 24 h passées et des 24 h prévues. Pour en changer, il faut franchir
le seuil de `hysteresis_c` : une journée douce en janvier ne fait pas basculer. En entre-saison, on relâche la
température voulue plutôt que de chauffer pour un petit écart. Jamais de froid moins de 12 h après du chaud, ni l'inverse.
"""
from __future__ import annotations

from dataclasses import dataclass

CHAUFFAGE, ENTRE, CLIM = "chauffage", "entre_saison", "climatisation"


@dataclass
class Saison:
    chauffage_sous_c: float = 12
    climatisation_au_dessus_c: float = 20
    hysteresis_c: float = 1.5
    tolerance_c: float = 1.5
    inversion_min_h: float = 12
    actuelle: str = CHAUFFAGE
    dernier_chaud: float | None = None      # secondes, dernier moment où la thermopompe chauffait
    dernier_froid: float | None = None

    def decider(self, passe: list[float], prevu: list[float]) -> str:
        v = [x for x in (*passe, *prevu) if x is not None]
        if not v:
            return self.actuelle
        m, bas, haut, h = sum(v) / len(v), self.chauffage_sous_c, self.climatisation_au_dessus_c, self.hysteresis_c
        if self.actuelle == CHAUFFAGE:
            self.actuelle = CLIM if m > haut + h else ENTRE if m > bas + h else CHAUFFAGE
        elif self.actuelle == CLIM:
            self.actuelle = CHAUFFAGE if m < bas - h else ENTRE if m < haut - h else CLIM
        else:
            self.actuelle = CHAUFFAGE if m < bas else CLIM if m > haut else ENTRE
        return self.actuelle

    def decalage(self) -> float:
        """À ajouter à la température voulue quand on chauffe."""
        return -self.tolerance_c if self.actuelle == ENTRE else 0.0

    def permis(self, mode: str, maintenant: float) -> bool:
        """La thermopompe peut-elle passer en « heat » ou « cool » maintenant ?"""
        interdit, dernier = (CHAUFFAGE, self.dernier_chaud) if mode == "cool" else (CLIM, self.dernier_froid)
        return self.actuelle != interdit and (dernier is None or maintenant - dernier >= self.inversion_min_h * 3600)
