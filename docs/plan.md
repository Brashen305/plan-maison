# Dessiner le plan

## À la souris

« Partir de Home Assistant » crée une pièce par zone, en grille, avec ses capteurs. **Mettre d'abord ses appareils dans les bonnes zones** dans Home Assistant (Paramètres > Appareils, zones) fait gagner beaucoup de temps.

Ensuite, « Modifier le plan » :
- glisser une pièce pour la déplacer, son coin pour l'agrandir ;
- au clavier : flèches, et Majuscule + flèches pour la taille ;
- vérifier dans le panneau son nom, ses capteurs et ses lumières ;
- « Enregistrer ». Tant que ce n'est pas fait, rien n'est gardé.

**L'unité est libre** (pieds ou mètres) : seules les proportions comptent. Garder la même partout, et partir du mur extérieur pour que les étages se ressemblent.

## Dans le fichier

`maison.yaml` permet en plus les **pièces en L** (`points`, dans l'ordre du contour) et les **infos** affichées partout. Exemple complet : [`exemples/maison.exemple.yaml`](../exemples/maison.exemple.yaml).

```yaml
- nom: Séjour
  points: [[0, 0], [20, 0], [20, 12], [12, 12], [12, 18], [0, 18]]
  climate: climate.sejour
```

| Champ | Rôle |
|---|---|
| `temperature`, `humidite` | Capteurs (`sensor.`). Sans capteur, la température du thermostat est utilisée |
| `climate` | Thermostat à régler |
| `lumieres` | `light.` ou `switch.` ; la liseuse les allume et les éteint ensemble |
| `ouvertures` | Portes, fenêtres, garage : affichage seulement |
| `mouvement` | Affichage seulement |
| `hors: true` | Terrasse, balcon : en pointillés |

`limites` (min et max) borne toutes les consignes envoyées. `commandes: false` met tout en lecture seule.

**Ne pas mettre comme lumière** un interrupteur qui alimente autre chose : chauffe-eau, congélateur, pompe de puisard. Tout ce qui est sur le plan peut être éteint d'un doigt.
