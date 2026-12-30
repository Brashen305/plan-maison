# Aspirateur robot

**Pas encore essayé chez nous** : c'est notre préparation avant l'achat d'un Roborock. À lire comme un plan, pas comme une recette éprouvée.

## Avant d'acheter

- Mesurer chaque seuil de porte, le dessous des meubles et la place de la station.
- Vérifier ce que l'intégration de Home Assistant donne pour le modèle exact : position, pièces, carte. Vérifier aussi ce qui passe par le nuage du fabricant.
- Connaître le délai de retour pour un robot déjà utilisé.

## Une seule source pour les réglages

Garder dans un fichier les pièces (plancher, eau, aspiration), les zones interdites et l'horaire. Le programme en tire les commandes ; rien n'est réglé à deux endroits.

- **Eau** : un maximum par sorte de plancher, que rien ne peut dépasser. Le bois commence au plus bas.
- **Zones par saison** : tapis d'entrée, sapin, équipement d'hiver. La date les active et les enlève.
- **Caler la carte du robot sur le plan** : au moins trois coins de murs vus sur les deux, non alignés, donnent l'échelle, la rotation et l'effet miroir. Refuser le calage si l'erreur dépasse 20 cm.

## Pièges trouvés en préparant

- Chez Roborock, la commande qui enregistre les zones interdites (`save_map`) **remplace toute la liste**, y compris les zones tracées dans l'application du fabricant. Refuser d'envoyer une liste incomplète, et essayer avec une seule zone d'abord.
- Aucune zone sur la station, sinon le robot peut rester pris.
- Envoyer les zones **avant** le premier ménage, surtout s'il y a des objets fragiles au sol.
- Dans un fichier YAML, une virgule dans un nom sans guillemets le coupe en deux. Refuser les clés inconnues.

## Départs automatiques

D'abord une semaine en simulation, avec la raison écrite à chaque fois. Partir seulement si tout est vrai : personne à la maison (avec un invité, à toi de choisir : tout sauf sa chambre, et un bouton « Rentrer » pour lui), batterie pleine, aucune erreur, assez de temps avant le retour. Une information manquante fait rester. Pendant un long voyage, aucun passage : personne ne peut le dépanner.
