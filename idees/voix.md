# Commandes vocales

Home Assistant comprend le français sans nuage. Deux morceaux : les phrases (Assist) et la reconnaissance de la voix (le module **Speech-to-Phrase**, local, rapide, limité aux phrases connues, donc fiable).

## Une phrase, une automatisation

```yaml
alias: "Voix : régler une pièce"
mode: queued
triggers:
  - trigger: conversation
    command: "(mets|règle|monte|baisse) [le ]salon à {temperature}[ degrés]"
actions:
  - variables:
      voulue: "{{ trigger.slots.temperature | float(0) }}"
  - if: "{{ 15 <= voulue <= 23 }}"
    then:
      - action: climate.set_temperature
        target: {entity_id: climate.salon}
        data: {temperature: "{{ voulue }}"}
      - set_conversation_response: "Le salon est à {{ voulue }} degrés."
    else:
      - set_conversation_response: "Je peux régler le salon entre 15 et 23 degrés."
```

`{temperature}` attrape ce qui est dit à cet endroit : toujours vérifier la valeur avant d'agir. Les apostrophes sont acceptées, pas le reste de la ponctuation.

## Une voix naturelle, en local

Le module officiel **Piper** remplace la voix de Google Traduction. Voix françaises : Siwis ou Jessica (femmes), Pierre ou Tom (hommes), accent de France. Sur un portable de 2012, une phrase est prête en une seconde ou moins, après une première à six secondes. Attention : Home Assistant répond « ok » à `tts.speak` même si la voix est en panne. Garder l'ancienne en secours.

## Leçons

- **Prévoir beaucoup de tournures.** Speech-to-Phrase ne comprend que les phrases prévues : « **dans** la salle de bain » en plus de « de la », « pour aujourd'hui », « s'il te plaît », « il va-tu neiger ». Noter les phrases ratées et les ajouter.
- **Redémarrer Speech-to-Phrase après chaque changement**, sinon le micro n'apprend pas les nouvelles phrases.
- **Une phrase inconnue peut être prise pour une voisine** : « allume le chauffe-eau » était entendu « allume le chauffage au bureau ». Prévoir les demandes interdites exprès, pour répondre non.
- **Écrire les pièces en toutes lettres** plutôt qu'avec un mot variable : un appareil inconnu n'est alors jamais accepté.
- Vérifier une phrase sans rien allumer : Outils de développement > Assist.
- Dire la réponse sur un haut-parleur de la maison : le téléphone est souvent en silencieux. Sauf pour la musique : une réponse la couperait.
- Répondre comme on parle : « de la neige ce soir, autour de zéro », pas « neige, 0 degrés ».
- **N'exposer à Assist que ce qu'on accepte de commander à la voix.** Pas le chauffe-eau, pas les serrures. Désactiver « Exposer les nouvelles entités ».
- Donner des surnoms aux pièces : buanderie, lavage, salle de lavage.
- La voix doit suivre les mêmes règles que les boutons : mêmes limites, même durée. « Mets le salon à 20 » vaut trois heures chez nous, puis l'horaire reprend.
- Répondre par ce qui a été fait, pas par « d'accord ».
- Le micro d'une page web exige une adresse https (voir [Serveur maison](serveur-maison.md)).

Leçon : pour une question (jamais pour un ordre), si Assist n'a pas compris la phrase, chercher le sujet par mots-clés et répondre quand même. Et ne jamais répondre « rien d'annoncé » quand la donnée n'a pas pu être lue : dire qu'on ne le sait pas.
