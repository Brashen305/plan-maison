"""Noter honnêtement un modèle qui prédit la température d'une pièce.

Deux règles apprises à la dure :
  - juger le modèle sur des jours qu'il n'a jamais vus, et le comparer à « rien ne bouge » (sinon une erreur de 0,5 °C semble
    bonne alors qu'une pièce stable la donne sans aucun modèle) ;
  - partir de TOUS les moments de la journée. Un essai aux 3 heures tombait, selon l'heure du calcul, sur les réchauffements
    du matin ou à côté : la même pièce passait de « prête » à « pas prête » sans que rien n'ait changé.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence


def noter(temperatures: Sequence[float], predire: Callable[[int, int], float], pas_min: int = 5, horizon_h: float = 6, depart_min: int = 30) -> tuple[float, float]:
    """`predire(i, n)` : température prévue n pas après le relevé i, sans regarder les mesures entre les deux.
    Rend (erreur du modèle, erreur de « rien ne bouge ») en °C, moyenne quadratique."""
    n, saut = int(horizon_h * 60 / pas_min), max(1, depart_min // pas_min)
    e, p = [], []
    for i in range(0, len(temperatures) - n, saut):
        e.append(predire(i, n) - temperatures[i + n])
        p.append(temperatures[i] - temperatures[i + n])
    if not e:
        raise ValueError("Pas assez de relevés")
    q = lambda v: round(math.sqrt(sum(x * x for x in v) / len(v)), 2)
    return q(e), q(p)
