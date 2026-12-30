# Plan de maison pour Home Assistant

Le plan de ta maison, étage par étage, branché sur Home Assistant : température de chaque pièce, thermostats, thermopompe, lumières, portes ouvertes. Sur le téléphone, l'ordinateur, et sur une **vieille liseuse** posée au mur.

![Plan sur ordinateur](docs/images/plan.png)

![Vue 3D](docs/images/vue3d.png)

| Sur le téléphone | Sur une liseuse |
|---|---|
| ![Téléphone](docs/images/telephone.png) | ![Liseuse](docs/images/liseuse.png) |

## Ce que ça fait

- **Plan à plusieurs étages**, dessiné à la souris dans la page. Il peut partir des étages et des zones déjà dans Home Assistant.
- **Vue 3D** en un toucher : chaque étage en relief, fabriqué tout seul à partir du plan. Une lueur montre ce qui chauffe, ce qui climatise et les lumières allumées.
- **Une pièce touchée** : température, humidité, consigne, lumières, porte ou fenêtre ouverte.
- **Thermopompe ou climatiseur** : température et mode (chauffage, clim, déshumidification…), même dans une pièce qui a aussi une plinthe. [Plinthes, plancher, système central](docs/plan.md#selon-le-chauffage-de-la-maison) : tout est prévu.
- **Écran de liseuse** : pages légères en noir et blanc, reliées par un code à 6 chiffres. Aucun jeton de Home Assistant sur la liseuse.
- **Prudent** : il ne peut commander que les thermostats, les thermopompes et les lumières placés sur le plan. Serrures, garage et chauffe-eau sont refusés dans le code.

Aussi dans ce dépôt :

| Dossier | Contenu |
|---|---|
| [`idees/`](idees) | **Nos idées et nos leçons** : serveur maison, défis Hilo, saisons, étude de la consommation, voix, annonces, absence, modèle thermique, vue 3D |
| [`support-mural/`](support-mural) | Support mural à imprimer en 3D pour un Kindle 10e génération |
| [`kindle/`](kindle) | Garder l'écran allumé quand la liseuse est branchée (facultatif) |

## Essayer sans rien brancher

```bash
cd plan_maison/app
pip install -r requirements.txt
DEMO=1 python -m plan
```

Ouvrir http://localhost:8099, puis http://localhost:8099/ecran pour la liseuse. Sous Windows (PowerShell) : `$env:DEMO=1; python -m plan`.

## Installer

- **Home Assistant OS** : ajouter ce dépôt dans la boutique, installer, ouvrir. → [guide](docs/installation.md)
- **Docker** : `deploiement/docker-compose.yml`. → [guide](docs/installation.md#docker)

Ensuite : [dessiner le plan](docs/plan.md), [relier une liseuse](docs/liseuse.md).

**Avec Claude** : lui donner l'adresse de ce dépôt et lui demander de lire `CLAUDE.md`. Il pose les questions et guide l'installation.

## État

Première version. Vérifié avec une maison simulée et un Home Assistant 2025.12 local (thermostat, thermopompe simulée, lumière). **Pas encore essayé** dans Home Assistant OS, avec de vrais appareils, ni sur une vraie liseuse (l'écran vient d'une version utilisée tous les jours sur un Kindle, mais il a été réécrit pour plusieurs étages).

Projet indépendant de Home Assistant, d'Amazon et d'Hydro-Québec.
