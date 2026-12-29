# Annonces

Une voix dans la maison est utile si elle est **rare**. Les nôtres :

| Annonce | Quand |
|---|---|
| Défi Hilo | Quand il est annoncé, puis 15 min avant la pointe, puis à la fin |
| Collecte | La veille à 19 h |
| Alerte d'Environnement Canada | Dès sa parution, une seule fois, résumée en une phrase |
| Déneigement | Le soir, si les feux de la rue sont allumés |

## Les règles qui comptent

- **Heures de silence**, différentes la semaine et la fin de semaine. Ce qui arrive la nuit est dit au matin.
- **À la bonne personne.** Un rappel (poubelles, météo) attend que la personne visée soit là : un invité ne compte pas pour les poubelles (mais il entend la météo : il sort aussi). Le nôtre a été dit à un invité, trois minutes après notre départ, et jamais répété. Il est maintenant gardé pour le retour, tant qu'il est encore utile, et dit 5 minutes après l'arrivée.
- **Dire le contenu, pas le titre.** « Bulletin météorologique spécial » n'apprend rien. Environnement Canada écrit « Quoi : », « Quand : » et met souvent la quantité dans les informations supplémentaires : l'annonce doit dire quoi, combien et quand (« neige et grésil, de 10 à 15 centimètres, de ce soir jusqu'à mardi »). Attendre que le texte soit lu, et regrouper plusieurs alertes en une annonce.
- **Une fois chacune.**
- **Un volume fixe pour l'annonce**, puis celui d'avant est remis.
- **Un interrupteur par sorte d'annonce.** Sans lui, quelqu'un finit par débrancher le haut-parleur.

## Exemple : la collecte

```yaml
alias: "Annonce : collecte demain"
triggers:
  - {trigger: time, at: "19:00:00"}
conditions:
  - {condition: time, weekday: [thu]}
  - {condition: numeric_state, entity_id: zone.home, above: 0}
actions:
  - action: tts.speak
    target: {entity_id: tts.ma_voix}
    data:
      media_player_entity_id: media_player.salon
      message: "Rappel : collecte demain matin."
```

`zone.home` compte les personnes suivies par Home Assistant, pas les invités. Cette automatisation simple ne répète rien : si tout le monde est sorti à 19 h, le rappel est perdu. Penser aux semaines décalées par un jour férié. Mieux que des dates écrites à la main : le module communautaire [Waste Collection Schedule](https://github.com/mampfes/hacs_waste_collection_schedule) lit le calendrier de plusieurs villes, dont Québec, Lévis, Laval, Longueuil et Montréal, congés compris. Garder le dernier calendrier lu et une règle simple en secours : un site de ville peut changer.

## Déneigement (Ville de Québec)

La Ville publie l'état de ses feux clignotants. [`extraits/deneigement.py`](extraits/deneigement.py) dit si un feu à moins de 120 m est allumé ou programmé. Garder la Ville comme référence avant de laisser l'auto dans la rue : une lecture peut manquer.
