# Étude de la consommation

Trois questions : qu'est-ce qui consomme, combien ça coûte, et est-ce que nos réglages rapportent vraiment.

## 1. Mesurer

Le compteur (par Hilo ou un autre moyen) et chaque plinthe donnent leur puissance. Dans Home Assistant : une aide « Intégrale » par capteur (méthode à gauche) pour obtenir des kWh, puis le tableau Énergie. **Le faire dès maintenant** : il n'y a pas de passé.

## 2. Estimer ce qui n'a pas de compteur

`thermopompe ≈ compteur − appareils mesurés − consommation de base`

Trois pièges : plafonner à ce que l'appareil peut tirer, et compter zéro quand il est au repos (sinon un four ou une sécheuse passe pour de la thermopompe) ; sauter les moments où le chauffe-eau tourne (3 kW lus avec un léger décalage faussent tout), et prendre la médiane de trois relevés (la bouilloire n'est pas une thermopompe). C'est une estimation, à présenter comme telle.

## 3. Compter le coût

Un tarif a des tranches, parfois un prix de pointe. Au tarif Flex D d'Hydro-Québec, l'hiver, depuis le 1er avril 2026 : 4,886 ¢ le kWh jusqu'à 40 kWh par jour, 9,103 ¢ ensuite, 46,463 ¢ pendant les pointes. **À vérifier chaque 1er avril.**

## 4. Comparer honnêtement deux hivers

Un hiver doux coûte moins cher sans aucun mérite. On compare donc à température égale :

1. Télécharger la consommation par jour dans l'Espace client d'Hydro-Québec.
2. Calculer les degrés-jours : `max(0, 18 − température moyenne)`.
3. Trouver la droite `kWh = base + pente × degrés-jours` sur l'hiver de référence.
4. Comparer chaque nouveau jour à ce que cette droite prévoyait.

Chez nous, la thermopompe donne environ **16 à 20 % de moins** qu'un hiver aux plinthes, encore sur peu de jours froids. Et des invités pendant deux semaines ont suffi à inverser le résultat, à cause de l'eau chaude : **mettre ces jours à part**.

Code : [`extraits/energie.py`](extraits/energie.py).
