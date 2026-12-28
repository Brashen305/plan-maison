# Défis Hilo

Hilo baisse ses thermostats pendant les pointes d'Hydro-Québec. Il ne connaît pas une thermopompe d'une autre marque, et ne tient pas compte de la météo.

| Phase | Thermostats Hilo | Thermopompe |
|---|---|---|
| Avant (préchauffage) | **Ne rien toucher** : Hilo s'en occupe | Consigne habituelle + 2 °C, ventilateur plus fort : on stocke au tarif bas |
| Pendant (réduction) | **Ne rien toucher** | 19 °C au plus ; + 1 ou + 2 si la pièce passe sous 16,5 °C |
| Après (reprise) | **Ne rien toucher** : Hilo remet ses consignes | Retour à l'horaire, ventilateur automatique |

La thermopompe garde la maison vivable pendant la pointe pour deux à trois fois moins d'électricité que les plinthes.

## Ce qu'il faut savoir

- Changer la consigne d'un thermostat **entre le début du préchauffage et la fin de la reprise** l'en fait sortir. Vérifier chaque automatisme, pas seulement ceux des défis : notre mode absence renvoyait ses consignes pendant le préchauffage et aurait sorti toutes les plinthes du défi. Trouvé en simulant un défi complet, maison vide.
- Maison vide : pas de préchauffage à la thermopompe.
- Un ordre retenu pendant le défi (retour à l'horaire, fin d'un séjour) doit être fait après, sinon il est perdu. Et un appareil qui ne participe pas au défi (plancher chauffant) doit pouvoir s'éteindre à l'heure.
- La participation se règle par thermostat dans l'application Hilo (matin et soir), à part des scénarios. Préchauffer seulement les pièces occupées : au tarif Flex D, on paie les kWh de la pointe, et une plinthe à l'arrêt ne coûte rien, préchauffée ou non.
- Le capteur de défi vaut `off`, `scheduled` ou `completed` **hors** défi. Les prendre pour un défi en cours a désactivé la moitié de notre application pendant des heures, sans aucune erreur visible.
- Attendre un quart d'heure après la fin avant de conclure que quelqu'un a touché un thermostat.
- Si quelqu'un règle la thermopompe à la main pendant un défi, on se retire jusqu'à la fin.
- Annoncer le défi la veille, puis la pointe 15 minutes avant : c'est le moment de partir le lave-vaisselle, ou pas.

Les valeurs (+ 2, 19 °C, 16,5 °C) sont prudentes et restent à ajuster selon la maison. Au moment d'écrire ces lignes, nous n'avons pas encore vécu une vraie pointe avec la thermopompe : la logique est testée, l'économie pas encore mesurée.

**Code complet** pour des thermostats Hilo (défis, préchauffage selon la météo, scènes, invitée) : [chauffage-hilo](https://github.com/Brashen305/chauffage-hilo), dans `chauffage_hilo/app/chauffage/moteur.py`.
