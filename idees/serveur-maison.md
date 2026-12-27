# Serveur maison

Un portable de 2012 (8 Go de mémoire) suffit largement. Il consomme peu, reste allumé et ne sert qu'à ça.

## Pourquoi pas l'ordinateur de tous les jours

Nous avons commencé par une machine virtuelle sur le PC. Une nuit, Home Assistant est resté figé plus de quatre heures sans que rien ne le relance. Un appareil dédié, avec une surveillance, a réglé ça.

## Ce qui tourne

| Où | Quoi |
|---|---|
| Portable | Proxmox VE (gratuit) |
| VM 100 | Home Assistant OS : 2 cœurs, 3 Go |
| Conteneur 101 | Nos applications : Debian, 1 Go |

Le conteneur est séparé pour qu'une erreur chez nous n'arrête jamais Home Assistant. **Si on veut seulement Home Assistant**, l'installer directement sur l'appareil est plus simple : Proxmox est utile quand on veut aussi autre chose.

## Installation

L'installation de Proxmox **efface tout le disque**. Prendre un câble réseau, pas le Wi-Fi, et retirer la batterie d'un vieux portable branché en permanence (elle peut gonfler).

1. Installer Proxmox VE depuis une clé USB, avec une adresse fixe hors de la plage automatique du routeur.
2. Copier le dossier `serveur/` sur la machine, puis en root :

| Script | Rôle |
|---|---|
| `1-apres-installation.sh` | Dépôts gratuits, mises à jour, couvercle fermé sans veille, sauvegarde hebdomadaire |
| `2-creer-vm-homeassistant.sh` | Télécharge et démarre Home Assistant OS |
| `3-surveillance.sh` | 15 min sans réponse : redémarrage et courriel ; santé du disque |
| `4-reseau-au-demarrage.sh` | Seulement si la machine ne voit pas son câble au démarrage |
| `mettre-a-jour.sh` | Dans le conteneur, chaque heure : nouvelle version seulement si les tests passent, sinon retour en arrière |

Lire un script avant de le lancer. Ils viennent d'une seule installation, adaptés ensuite pour ce dépôt : la version adaptée n'a pas été relancée sur une machine neuve.

## Accès hors de la maison

**Tailscale**, gratuit pour un usage personnel. Aucun port ouvert sur le routeur, jamais Home Assistant directement sur Internet. `tailscale serve` donne aussi une adresse https, nécessaire pour utiliser le micro dans une page.

## Leçons

- **Panne de courant** : vérifier dans le BIOS si la machine se rallume seule. La nôtre ne sait pas le faire : il faut appuyer sur le bouton.
- **Sauvegarde hors de la maison**, et en restaurer une pour vrai. Garder la clé de chiffrement de Home Assistant ailleurs que sur le serveur.
- **Un signe de vie externe** (healthchecks.io, gratuit) prévient quand le serveur entier est éteint. Lui ne peut pas le faire.
- **Jamais deux copies de l'application** en marche : elles se contredisent.
