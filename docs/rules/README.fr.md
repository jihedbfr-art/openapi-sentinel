# Règles

[English version](README.md)

Une page par règle : ce qu'elle contrôle, pourquoi, un exemple avec la sortie réelle, ce qu'elle laisse passer et comment la désactiver. Les identifiants sont stables : une règle qui change de sens reçoit un nouvel identifiant.

## `lint` : conventions

| Règle | Niveau | Contrôle |
|---|---|---|
| [S001](S001.fr.md) | error / warn | `operationId` présent et unique |
| [S002](S002.fr.md) | warn | le `GET` de collection accepte `fields`, `offset`, `limit` |
| [S003](S003.fr.md) | warn | la réponse 200 du `GET` de collection déclare `X-Total-Count`, `X-Result-Count` |
| [S004](S004.fr.md) | warn | les schémas avec `href` ont aussi `id` et `@type` |
| [S005](S005.fr.md) | warn | les opérations déclarent 400, 500, et 404 sur les chemins à identifiant |
| [S006](S006.fr.md) | info | un point d'inscription `POST /hub` existe |
| [S007](S007.fr.md) | warn | `info.version` est renseigné |
| [S008](S008.fr.md) | info | les opérations ont un résumé ou une description |

Les conventions viennent de cinq fichiers publics ; [conventions.fr.md](../conventions.fr.md) dit lesquels, et sur quels points les règles sont plus souples que les fichiers.

## `diff` : ruptures

Tout constat de `diff` fait sortir la commande avec le code 1.

| Règle | Signale |
|---|---|
| [D001](D001.fr.md) | chemin supprimé |
| [D002](D002.fr.md) | opération supprimée |
| [D003](D003.fr.md) | nouvelle entrée obligatoire |
| [D004](D004.fr.md) | réponse 2xx supprimée |
| [D005](D005.fr.md) | champ de réponse supprimé |
| [D006](D006.fr.md) | type de champ modifié |
| [D007](D007.fr.md) | entrée de requête supprimée |
| [D008](D008.fr.md) | champ de réponse devenu facultatif |
| [D009](D009.fr.md) | valeurs d'énumération modifiées dans le sens qui gêne l'appelant |

`oneOf` et `anyOf` ne sont pas comparés : [ce que cela produit](variants.fr.md).

## Désactiver des règles

`--ignore S006,D007` en ligne de commande, `ignore: S006,D007` dans l'Action GitHub. Détails dans le [README](../../README.fr.md#désactiver-une-règle).
