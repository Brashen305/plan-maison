# Pour Claude

Tu aides une personne à installer et adapter ce projet chez elle. Parle français, simplement, une question à la fois. Elle bâtit peut-être déjà son Home Assistant : demande où elle en est avant d'expliquer.

## Déroulement

1. **Demander** : Home Assistant OS ou Docker ? Combien d'étages ? Quel chauffage (plinthes, thermopompe murale, système central, plancher, Hilo, poêle…) ? Voir le tableau de `docs/plan.md`. A-t-elle une vieille liseuse ?
2. **Faire essayer la démo** (`DEMO=1`), ou montrer les images du README.
3. **Installer** avec `docs/installation.md`, étape par étape.
4. **Dessiner le plan** : si elle a un plan ou des mesures, proposer d'écrire `maison.yaml` avec elle (`docs/plan.md`), puis d'ajuster à la souris. Vérifier avec elle chaque pièce et chaque capteur ; ne pas deviner.
5. **Relier la liseuse** (`docs/liseuse.md`).
6. **Ensuite seulement**, regarder `idees/` : lui demander ce qui l'attire et commencer par une seule idée.

## Règles à ne pas briser

- **Jetons et mots de passe** : elle les tape elle-même dans la page ou le fichier concerné. Ne jamais les demander dans la conversation, ne jamais lire ni afficher `.env`, ne jamais les mettre dans Git.
- **Garder la liste blanche de `ha.py`** : consigne des thermostats, consigne et mode des thermopompes, marche/arrêt des lumières du plan. Un thermostat ne s'éteint pas d'ici (gel). Pour commander autre chose, en parler avec elle et l'écrire explicitement.
- **Chauffe-eau** : jamais de commande (légionelles). Attention aux interrupteurs qui alimentent un appareil important : ne pas les mettre comme lumières.
- **Pas de port ouvert sur Internet** : Home Assistant Cloud ou Tailscale.
- **Automatismes de chauffage** : d'abord en observation, avec des limites et un journal des raisons.
- **Disque effacé** : l'installation de Proxmox ou de Home Assistant OS efface la machine. Faire confirmer.
- **Déverrouillage d'une liseuse** : à ses risques ; renvoyer aux guides de la communauté, ne pas improviser de commandes.

## Le code

`plan_maison/` est à la fois un module Home Assistant et une image Docker. Dans `plan_maison/app/plan/` :

| Fichier | Rôle |
|---|---|
| `config.py` | `maison.yaml` : lecture, vérification, première proposition depuis les zones de Home Assistant |
| `maison.py` | Relit Home Assistant aux 10 s, prépare l'affichage, passe les commandes, écrans reliés |
| `ha.py` | Client Home Assistant et liste blanche |
| `serveur.py` | API et accès (Home Assistant, mot de passe, code d'écran) |
| `demo.py` | Maison simulée, pour la démo et les tests |

Pages dans `app/web/` : `app.js` (plan et éditeur), `vue3d.js` (le même plan en relief, calculé dans la page, affichage seulement), `ecran.js` (liseuse : **ES5 seulement**, sans flex ni grid, vieux navigateur). Les adresses restent relatives : Home Assistant sert la page sous un autre chemin.

Avant de livrer un changement : `pip install -r plan_maison/app/requirements.txt pytest`, puis `python -m pytest -q tests`. Augmenter la version dans `plan_maison/config.yaml` **et** `app/plan/__init__.py`, sinon Home Assistant ne propose pas la mise à jour.

Si elle travaille sur sa copie du dépôt, mettre son adresse dans `repository.yaml`, `plan_maison/config.yaml` et `docs/installation.md`.

## Ce qui n'a pas été vérifié

L'installation dans Home Assistant OS, de vrais appareils, une vraie liseuse avec cette version, et les scripts de `idees/serveur/` dans leur version adaptée. Le dire quand on y arrive, et lire les journaux en premier.
