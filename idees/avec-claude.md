# Travailler avec Claude

Presque tout ici a été écrit avec Claude, par conversation. Ce qui a fait la différence :

- **Un dépôt Git comme seule vérité**, avec un `CLAUDE.md` qui dit comment travailler, et un journal des décisions et de leurs raisons. Une nouvelle conversation reprend là où l'autre s'est arrêtée.
- **Des tests**, et une mise à jour automatique qui refuse une version dont les tests échouent.
- **Un mode simulation** pour tout ce qui commande un appareil. On lit une semaine ce qu'il aurait fait.
- **Des limites écrites** : ce qui n'est jamais commandé, ce qui demande un accord.
- **Les mots de passe et les jetons se tapent soi-même**, dans la page concernée. Jamais dans la conversation, jamais dans Git.
- **Des photos et des mesures.** Claude se trompe sur ce qu'il ne voit pas : une plinthe dessinée sur le mauvais mur est restée là deux semaines.
- **Demander « comment le sais-tu ? »** Un beau chiffre peut venir d'une mesure chanceuse. Ça nous est arrivé.

## Pouvoir s'en passer

Une fois construit, le système doit vivre sans Claude. Notre règle : une nouveauté n'est pas finie tant qu'on ne peut pas la régler soi-même.

- **Réglages dans Home Assistant.** Une page d'« Entrées » (`input_number`, `input_select`, `input_datetime`, `input_boolean`) ; l'application les lit et les pose par-dessus son fichier. Elle garde la dernière bonne valeur si Home Assistant ne répond pas.
- **« Enregistrer » et « Annuler ».** Les changements restent des brouillons jusqu'à l'appui. Tout ou rien : deux valeurs qui se contredisent bloquent l'enregistrement, avec la raison.
- **Un interrupteur pour revenir aux valeurs d'origine**, et un autre pour tout mettre en pause.
- **Ne pas donner de valeur « initiale » à une Entrée** : Home Assistant y reviendrait à chaque redémarrage.
- **Tenir la liste de ce qui dépend encore de Claude**, et la vider.
