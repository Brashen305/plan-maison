# Vue 3D

> **Une vue 3D simple est déjà dans l'application** (bouton « 3D », depuis la version 0.3.0) : elle se fabrique toute seule à partir du plan. Cette page décrit l'étape suivante, une image réaliste avec les meubles, faite à la main.

Une image de la maison vue d'en haut, en coupe, où chaque pièce s'éclaire quand elle chauffe.

Ce n'est pas de la 3D en direct : ce sont des **images calculées d'avance**, ce qui reste fluide partout.

1. Décrire la maison en Python avec Blender (`pip install bpy`) : murs, planchers, meubles simples, aux cotes du plan. Une fonction `boite(x0, y0, x1, y1, bas, haut, matière)` fait 80 % du travail.
2. Calculer une image par ambiance (jour, nuit, hiver, été) avec une caméra **orthographique** : une position du plan tombe toujours au même endroit de l'image.
3. Calculer une image par appareil, **tout éteint sauf sa lueur**. Le noir devient transparent.
4. Dans la page, empiler l'image de fond et les lueurs, affichées quand l'appareil chauffe. Les étiquettes se placent avec les coordonnées exportées par le script.

À prévoir : une vingtaine de minutes de calcul au complet, beaucoup d'allers-retours pour les meubles, et des photos de chaque pièce. Pour une maison, faire une image par étage.

Leçons : adoucir les lueurs sur les planchers pâles, sinon la pièce semble brûlée ; et comparer toute source extérieure (carte, photo de rue) au vrai plan. Une épingle de carte peut montrer la maison du voisin.

**Sur téléphone**, la vue complète est trop petite pour tout montrer : n'y garder que les températures, et s'approcher de la pièce touchée (un simple agrandissement de l'image). Trois pages à glisser (3D, plan, réglages) évitent de descendre jusqu'aux réglages : la pièce choisie suit d'une page à l'autre, et une petite fiche en bas donne la température, la consigne et deux flèches.

Pour les meubles, partir des mesures et du plan, pas d'une photo : la perspective trompe facilement d'un mètre. Montrer un croquis rapide (peu de calcul) avant de lancer les images finales. Et couper bas les murs du côté de la caméra, sinon ils cachent ce qui est derrière. Noter ce qui est inventé ou déplacé, pour ne pas s'y fier plus tard.
