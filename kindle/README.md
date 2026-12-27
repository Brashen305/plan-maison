# Kindle toujours allumé quand il est branché

Facultatif, et seulement pour un Kindle déjà déverrouillé. Utilisé chaque jour sur un **Kindle 10e génération (KT4)**, version 5.18.1.1.1. Sur un autre modèle, rien n'est garanti.

1. Brancher le Kindle à l'ordinateur.
2. À sa racine, créer le dossier `plan-maison` et y copier `fenetre` et `adresse.txt`. **Mettre dans `adresse.txt` la vraie adresse de l'écran**, sur une seule ligne.
3. Copier `plan-demarrer.sh` et `plan-arreter.sh` dans `documents`. Ils apparaissent comme des livres.
4. Éjecter, brancher à un chargeur mural, ouvrir « Plan de maison - DEMARRER ».

- Branché : la page s'ouvre et reste allumée, après une vingtaine de secondes. Débranché : liseuse normale.
- Rien n'est installé dans le système : après un redémarrage du Kindle, rouvrir « DEMARRER ».
- Écran figé : tenir le bouton 40 secondes.
- Ça ne marche pas : `plan-journal.txt` et `plan-navigateur.txt`, à la racine, disent pourquoi. La prise est lue dans `/sys/class/power_supply/bd71827_ac/online` ; ce chemin change selon le modèle (variable `PRISE` du script).

`fenetre` agrandit la page par-dessus la barre du Kindle. Son code est dans `fenetre.c`, avec la commande pour le recompiler. Sans lui, tout marche, mais la barre reste visible.

Les scripts viennent d'une version utilisée tous les jours ; seuls l'adresse et les noms ont changé, et ces changements n'ont pas été essayés sur un appareil.
