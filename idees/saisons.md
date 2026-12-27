# Saisons

Pour ne pas chauffer le matin et climatiser l'après-midi.

| Moyenne extérieure (24 h passées + 24 h prévues) | Saison |
|---|---|
| Sous 12 °C | Chauffage |
| Entre les deux | Entre-saison : on relâche la consigne de 1,5 °C et on laisse la maison flotter |
| Au-dessus de 20 °C | Climatisation |

- **1,5 °C d'hystérésis** : une journée douce en janvier ne change rien.
- **12 heures** au minimum entre du chaud et du froid.
- À chaque changement, un rappel de ce qui se fait à la main : sens du ventilateur de plafond, filtres.

Code : [`extraits/saison.py`](extraits/saison.py). Le chauffage est utilisé tous les jours ; la partie climatisation attend son premier été.
