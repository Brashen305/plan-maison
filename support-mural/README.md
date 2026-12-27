# Support mural pour Kindle

Pour un **Kindle 10e génération dans son étui officiel en tissu**, rabat replié derrière. On le pose, il se branche ; on le soulève, il se débranche.

![Aperçu](apercu.png)

| Fichier | Rôle |
|---|---|
| `station.stl` | Le support, une seule pièce, 128 × 157 × 23 mm |
| `gabarit.stl` | Tranche de 2 cm, pour vérifier que l'étui entre avant d'imprimer le reste |
| `support_kindle.py`, `station.step` | Pour l'adapter : cotes en haut du fichier Python (CadQuery) |

**Impression** : debout comme dans le fichier, sans supports, avec bordure (brim), couches de 0,2 mm, 3 parois, 15 %. PLA ou PETG.

**Montage**
1. Poser le Kindle dans le support, à plat sur la table.
2. Brancher la fiche micro-USB par l'arrière.
3. Un peu de colle chaude autour du **bas** de la fiche, loin de la prise. Laisser refroidir avant de soulever.
4. Essayer plusieurs fois, puis fixer au mur avec trois vis à tête fraisée. Sonder avant de percer.

Autre liseuse ou autre étui : changer `LARGEUR`, `HAUTEUR`, `EPAISSEUR`, `PRISE_X` et `PRISE_Z`, relancer le script, et **imprimer d'abord le gabarit**.

Mesuré sur un seul étui, à ± 1 mm. Au 27 décembre 2026, pas encore imprimé.
