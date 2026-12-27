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

`{temperature}` attrape ce qui est dit à cet endroit : toujours vérifier la valeur avant d'agir. Une phrase ne peut contenir ni apostrophe ni ponctuation.

## Leçons

- **N'exposer à Assist que ce qu'on accepte de commander à la voix.** Pas le chauffe-eau, pas les serrures. Désactiver « Exposer les nouvelles entités ».
- Donner des surnoms aux pièces : buanderie, lavage, salle de lavage.
- La voix doit suivre les mêmes règles que les boutons : mêmes limites, même durée. « Mets le salon à 20 » vaut trois heures chez nous, puis l'horaire reprend.
- Répondre par ce qui a été fait, pas par « d'accord ».
- Le micro d'une page web exige une adresse https (voir [Serveur maison](serveur-maison.md)).
