# Absence et invités

## Maison vide

D'après la position du téléphone (application Home Assistant) et l'intégration Proximité :

- Parti depuis **2 h** : 17 °C partout. Après **24 h** : 15 °C. Jamais sous le minimum de la pièce.
- De retour à **moins de 5 km** : l'horaire reprend, c'est le préchauffage.
- **Retour du soir** : l'heure habituelle est apprise (médiane des dernières semaines, semaine et fin de semaine à part), et on part à l'avance selon l'écart à combler.
- Un bouton « Je pars » / « Je reviens » corrige tout le reste.

Ce qui nous a piégés :
- **Position inconnue n'est pas absent.** Un téléphone éteint ne doit pas refroidir la maison.
- **« Je pars » se touche avant de sortir.** Le téléphone est encore là : ne pas annuler tout de suite.
- **Un invité attendu demain n'est pas présent.** Le compter dès la veille bloquait l'absence toute une soirée.

- **Un séjour fini doit disparaître de la page**, pas seulement du chauffage : on croit sinon que l'invité bloque encore quelque chose.

À plusieurs dans la maison, l'absence commence quand **tout le monde** est parti.

## La chambre d'amis

Un code QR imprimé près du thermostat ouvre une page avec **une seule pièce**, de 18 à 22 °C, le temps du séjour. Entre deux visites, le même code affiche « pas d'invités en ce moment » : la carte reste au mur.

La chambre est chauffée 2 à 3 h avant l'arrivée, puis revient seule à sa température. Code : la page `invite` de [chauffage-hilo](https://github.com/Brashen305/chauffage-hilo).
