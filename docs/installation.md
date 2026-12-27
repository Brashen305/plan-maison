# Installation

## Home Assistant OS

1. Paramètres > Applications (« Modules complémentaires » dans les versions plus anciennes) > boutique > menu ⋮ > **Dépôts**.
2. Coller `https://github.com/Brashen305/plan-maison`.
3. Installer **Plan de maison** (quelques minutes : l'image se construit sur place), le démarrer, puis activer « Afficher dans la barre latérale ».
4. Ouvrir **Plan** et choisir « Partir de Home Assistant ». Suite : [dessiner le plan](plan.md).

Aucun jeton à créer : Home Assistant donne lui-même l'accès au module. Le plan est gardé dans `maison.yaml`, dans le dossier de configuration du module, donc dans les sauvegardes.

Le mot de passe, dans les options, sert seulement à ouvrir la page en direct sur le port 8099, sans passer par Home Assistant. Sans mot de passe, cette porte reste fermée ; la liseuse, elle, se relie par un code.

## Docker

```bash
cd deploiement
cp exemple.env .env        # puis le remplir soi-même
docker compose up -d --build
```

Dans `.env` : l'adresse de Home Assistant, un jeton (ton profil > Sécurité > Jetons d'accès de longue durée) et un mot de passe pour la page. Ce fichier ne va jamais dans Git.

## Hors de la maison

Home Assistant Cloud ou Tailscale. **Ne pas ouvrir le port 8099 sur le routeur.**

## Dépannage

| Symptôme | Quoi regarder |
|---|---|
| « Jeton refusé » | Docker : créer un nouveau jeton |
| « Home Assistant injoignable » | Docker : l'adresse, vue depuis le conteneur (pas `localhost`) |
| Pièce sans température | Le capteur choisi est-il disponible dans Home Assistant ? |
| Pas de boutons − et + | Appareil éteint, en ventilation ou à deux consignes (chaud et froid), ou commandes désactivées |
| `maison.yaml` refusé | Le message dit la pièce et le champ. La version d'avant est dans `maison.yaml.avant` |
