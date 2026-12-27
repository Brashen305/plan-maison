# Modèle thermique

Le but : savoir combien de temps une pièce met à se réchauffer selon le froid, pour préchauffer juste assez, au tarif le plus bas.

## Le principe

La température d'une pièce monte avec sa plinthe et baisse avec l'écart vers dehors et vers les pièces voisines :

`variation = a × puissance − b × (pièce − dehors) − c × (pièce − voisine) + d`

On trouve a, b, c et d pour chaque pièce avec quelques semaines de relevés aux 5 minutes. Une version simple, une pièce à la fois : [`modele.py` de chauffage-hilo](https://github.com/Brashen305/chauffage-hilo/blob/main/chauffage_hilo/app/chauffage/modele.py).

## Ce qui complique tout

- **Les portes.** Ouverte ou fermée, une chambre n'est plus la même pièce. Il faut le savoir ou le déduire.
- **Les demi-degrés.** Beaucoup de thermostats arrondissent : mesurer sur 30 minutes au moins.
- **Le voisin du dessous.** Son chauffage compte.
- **Les jours à part** (grande cuisine, visite) : les noter et les exclure.

## Noter le modèle sans se mentir

1. **À l'aveugle** : l'ajuster sur les premiers 70 % des jours, le juger sur les 30 % qu'il n'a jamais vus.
2. **Contre « rien ne bouge »** : une pièce stable donne une petite erreur sans aucun modèle. Il doit faire mieux.
3. **À toute heure** : nous partions d'un essai toutes les 3 heures. Selon l'heure du calcul, on tombait ou non sur les réchauffements du matin, et la note du salon passait de 0,87 à 1,09 °C sans que rien n'ait changé. Avec un essai toutes les 30 minutes : 0,98 à 1,06.

Code : [`extraits/aveugle.py`](extraits/aveugle.py).

**Où nous en sommes** : l'erreur à 6 h est d'environ 0,8 à 1 °C, et notre seuil est de 0,8. Tant qu'il n'est pas atteint, le programme optimisé calcule sans commander. C'est la partie la plus longue, et la maison est déjà confortable sans elle.
