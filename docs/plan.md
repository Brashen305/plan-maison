# Dessiner le plan

## À la souris

« Partir de Home Assistant » crée une pièce par zone, en grille, avec ses capteurs. **Mettre d'abord ses appareils dans les bonnes zones** dans Home Assistant (Paramètres > Appareils, zones) fait gagner beaucoup de temps.

Ensuite, « Modifier le plan » :
- glisser une pièce pour la déplacer, son coin pour l'agrandir ;
- au clavier : flèches, et Majuscule + flèches pour la taille ;
- vérifier dans le panneau son nom, ses capteurs et ses lumières ;
- « Enregistrer ». Tant que ce n'est pas fait, rien n'est gardé.

**L'unité est libre** (pieds ou mètres) : seules les proportions comptent. Garder la même partout, et partir du mur extérieur pour que les étages se ressemblent.

## En 3D

Le bouton « 3D », au-dessus du plan, met l'étage en relief. Rien à préparer : murs et planchers viennent des mêmes pièces. Le choix est gardé sur chaque appareil, et on modifie toujours le plan à plat.

Pour un beau résultat, **coller les pièces l'une contre l'autre** : un petit espace entre deux pièces donne deux murs. Cocher « Dehors » pour une terrasse : elle devient un plancher de bois, sans murs.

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
| `thermopompe` | Thermopompe ou climatiseur (`climate.`) : consigne **et** mode. Peut côtoyer un thermostat dans la même pièce |
| `lumieres` | `light.` ou `switch.` ; la liseuse les allume et les éteint ensemble |
| `ouvertures` | Portes, fenêtres, garage : affichage seulement |
| `mouvement` | Affichage seulement |
| `hors: true` | Terrasse, balcon : en pointillés |

`limites` (min et max) borne les consignes envoyées ; en climatisation, c'est de 18 à 30 °C. `commandes: false` met tout en lecture seule.

## Selon le chauffage de la maison

| Installation | Comment la mettre |
|---|---|
| Plinthes ou convecteurs | Un `climate` par pièce |
| Plancher chauffant | Un `climate`. Il réagit en heures : le régler peu souvent |
| Thermopompe murale, une ou plusieurs têtes | `thermopompe` dans la pièce où est chaque tête, avec le `climate` de la plinthe s'il y en a une |
| Système central (air ou eau), un thermostat | L'appareil dans la pièce où est le thermostat : `thermopompe` s'il climatise aussi, sinon `climate`. Un simple capteur de température dans les autres |
| Système central à zones | Le thermostat de chaque zone, dans sa pièce principale |
| Poêle ou foyer | Un capteur de température. Pas de commande |
| Échangeur d'air, humidificateur, compteur | En `infos`, affichage seulement |

Un appareil réglé en « chaud et froid » avec deux consignes s'affiche, mais se règle dans Home Assistant. Les modes d'une thermopompe se changent sur le téléphone ou l'ordinateur ; la liseuse règle seulement la température.

**Ne pas mettre comme lumière** un interrupteur qui alimente autre chose : chauffe-eau, congélateur, pompe de puisard. Tout ce qui est sur le plan peut être éteint d'un doigt.
