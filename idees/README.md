# Idées et leçons

Ce que nous avons construit autour du chauffage d'un appartement, avec des thermostats Hilo, une thermopompe murale et Home Assistant. Rien ici n'est obligatoire : le plan de maison fonctionne sans. Chaque page dit ce que ça fait, comment, et ce qui a mal tourné.

| Idée | À quoi ça sert | Effort |
|---|---|---|
| [Serveur maison](serveur-maison.md) | Un vieux portable fait tourner Home Assistant et le reste, se surveille et se met à jour seul | Une soirée |
| [Défis Hilo](defis-hilo.md) | Préchauffer, passer la pointe sans avoir froid, puis reprendre l'horaire | Moyen |
| [Thermopompe et plinthes](thermopompe.md) | La faire travailler d'abord, et bien mesurer la température | Une heure |
| [Saisons](saisons.md) | Chauffage, entre-saison, climatisation, sans aller-retour | Petit |
| [Étude de la consommation](consommation.md) | Coût par appareil et vraie comparaison entre deux hivers | Moyen |
| [Commandes vocales](voix.md) | « Mets le salon à 20 », en français et en local | Petit |
| [Annonces](annonces.md) | Défis, collectes, météo, déneigement, sur les haut-parleurs | Petit |
| [Absence et invités](absence-et-invites.md) | Maison vide au frais, retour au chaud, code QR pour la chambre d'amis | Moyen |
| [Modèle thermique](modele-thermique.md) | Prédire chaque pièce pour préchauffer juste assez | Gros |
| [Vue 3D](vue-3d.md) | La maison en 3D, avec les pièces qui chauffent | Gros |
| [Aspirateur robot](aspirateur.md) | Zones, eau par plancher et départs quand la maison est vide (plan, pas encore essayé) | Moyen |
| [Travailler avec Claude](avec-claude.md) | Comment garder un projet comme ça en main | — |

Les petits programmes de [`extraits/`](extraits) se lancent et se copient seuls (Python, sans dépendance) ; les tests du dépôt les vérifient.

## Par où commencer

1. Le serveur, avec ses sauvegardes et sa surveillance. Tout le reste en dépend.
2. Le tableau Énergie de Home Assistant, le plus tôt possible : il ne remonte pas dans le passé.
3. Les annonces : peu d'effort, utiles tous les jours.
4. Les automatismes de chauffage, **en observation d'abord** : une semaine où l'application écrit ce qu'elle ferait, sans rien commander.

## Cinq règles qui nous ont évité des ennuis

1. **Une liste blanche.** L'application ne peut écrire que sur quelques appareils nommés. Le reste est refusé dans le code, pas seulement caché dans la page.
2. **Le chauffe-eau, jamais.** Trop froid, il devient un risque pour la santé (légionelles). Lecture seulement.
3. **Les appareils continuent sans nous.** Si le serveur meurt, chaque thermostat garde sa consigne et son horaire d'origine.
4. **Le mur gagne.** Un réglage fait au thermostat est respecté jusqu'au prochain changement d'horaire.
5. **Toujours dire pourquoi.** « Préchauffage pour 17 h, −18 °C dehors » évite la plupart des questions.
