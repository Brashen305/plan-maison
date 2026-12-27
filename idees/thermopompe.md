# Thermopompe et plinthes

## La thermopompe d'abord

Une plinthe rend 1 kWh de chaleur par kWh. Notre thermopompe murale en rend 3,8 à 8 °C et encore près de 2 à −15 °C, selon sa fiche. Elle est donc plus avantageuse même par grand froid ; c'est sa puissance qui baisse, pas sa rentabilité.

- La thermopompe reçoit la température voulue.
- Les plinthes de la même zone reçoivent **1,5 °C de moins** : elles ne partent que si elle ne suffit plus.
- Si elle disparaît de Home Assistant **et** que la pièce refroidit d'un degré, les plinthes prennent le relais, et on reçoit une alerte. Une absence seule ne suffit pas : elle chauffe souvent très bien sans nous.

## Mesurer au bon endroit

Le capteur d'une unité murale est en hauteur, dans son propre air chaud. Le nôtre lisait **3 °C de trop** : elle s'arrêtait trop tôt.

Beaucoup de télécommandes ont une fonction qui mesure la température là où elles sont (*I FEEL* chez Gree, *Follow Me* ailleurs). L'écart est tombé à environ 1 °C.

- Placer la télécommande à hauteur de vie, hors du souffle, **en vue** de l'appareil.
- Le signal peut se perdre. Symptôme : la lecture saute de plusieurs degrés d'un coup, et l'appareil fait des cycles courts. Un appui sur la télécommande suffit souvent.
- Pour vérifier après coup : la télécommande envoie sa mesure environ toutes les 10 minutes. Des changements calés sur ce rythme viennent d'elle.

## Petits réglages

- Volets : vers le bas en chauffage, plus haut en climatisation, sans viser un obstacle proche.
- Ventilateur de plafond l'hiver : vitesse basse, sens horaire, il ramène l'air chaud.
- La nuit, éviter le mode « sommeil » si une application gère déjà l'horaire : les deux déplacent la consigne.
- Pas d'adresse IP réservée dans notre cas : avec notre modem, la réservation empêchait l'appareil de se connecter.
