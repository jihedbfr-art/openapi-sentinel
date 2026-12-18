# Sentinel et oasdiff sur une comparaison réelle

[English version](comparison.md)

Cette page rapporte une seule mesure : `openapi-sentinel` 0.2.1 et [oasdiff](https://github.com/oasdiff/oasdiff) 1.44.0 (Apache-2.0) lancés sur la même paire de fichiers, TMF620 Product Catalog 4.0.0 et 4.1.0, le 15 décembre 2026. Ce n'est pas un classement. Les autres outils du domaine (Spectral, Redocly CLI, vacuum, openapi-diff) n'ont pas été lancés : on n'en dit rien.

## Ce qui a été lancé

Les deux fichiers sont les fichiers Swagger 2.0 du commit épinglé décrit dans les [conventions](conventions.fr.md#la-rejouer) ; `tools/replay_reference.py` les télécharge et contrôle leur SHA-256. Le binaire oasdiff est l'archive Windows de la release, vérifiée avec le `checksums.txt` de la release.

```bash
openapi-sentinel diff TMF620-ProductCatalog-v4.0.0.swagger.json TMF620-ProductCatalog-v4.1.0.swagger.json
oasdiff breaking      TMF620-ProductCatalog-v4.0.0.swagger.json TMF620-ProductCatalog-v4.1.0.swagger.json
```

Sentinel signale 174 constats (D005 32, D006 76, D007 62, D008 4). oasdiff signale 278 changements cassants, tous dans des corps de requête.

## Où les deux listes se recoupent

| Changement | oasdiff | Sentinel |
|---|---|---|
| Champ de requête supprimé | 62 (`request-parameter-property-removed`) | 62 (D007), sur les mêmes opérations |
| Type d'un champ de requête resserré | 44 : 32 `string` vers `integer`, 12 `number/float` vers `integer` | 44 (D006 dans des corps de requête), sur les mêmes opérations |
| `format` d'un champ de requête resserré (`none` vers `uri` 162, `none` vers `base64` 10) | 172 | aucun : `format` n'est pas comparé |
| Champ de réponse supprimé | aucun | 32 (D005) |
| Type d'un champ de réponse modifié | aucun | 32 (D006) |
| Champ de réponse devenu facultatif | aucun | 4 (D008) |

Le recoupement est fait opération par opération, pas seulement sur les totaux. 62 + 44 + 172 = 278 pour oasdiff ; 62 + 44 + 32 + 32 + 4 = 174 pour Sentinel.

## Pourquoi oasdiff ne dit rien des réponses ici

Sur ces deux fichiers, oasdiff ne signale aucun changement côté réponse. Un test plus petit montre d'où vient l'écart : la même modification, écrite une fois en Swagger 2.0 et une fois en OpenAPI 3.0.

```yaml
# sw_old.yaml (Swagger 2.0)
swagger: "2.0"
info: {title: Orders, version: "1.0"}
produces: [application/json]
paths:
  /order/{id}:
    get:
      parameters:
        - {name: id, in: path, required: true, type: string}
      responses:
        "200":
          description: OK
          schema:
            type: object
            properties:
              id: {type: string}
              total: {type: string}
              note: {type: string}
```

`sw_new.yaml` est le même fichier avec `total: {type: integer}` et sans la ligne `note`. La paire OpenAPI 3.0 (`oa_old.yaml`, `oa_new.yaml`) a le même contenu, écrit avec `openapi: 3.0.3` et `content: application/json: schema:` sous la réponse.

| Paire | `oasdiff breaking` | `openapi-sentinel diff` |
|---|---|---|
| Swagger 2.0 | No breaking changes to report | D005 `note` supprimé, D006 `total` string -> integer (code 1) |
| OpenAPI 3.0 | `response-property-type-changed` pour `total` | D005 `note` supprimé, D006 `total` string -> integer (code 1) |

Pour la paire Swagger 2.0, `oasdiff diff` voit bien la modification, mais la range sous `responses > "200" > extensions > schema` au lieu de la lire comme un schéma. C'est ce que montre la sortie ; la raison, à l'intérieur d'oasdiff, n'a pas été étudiée. Il en va de même avec des tableaux, des `$ref`, un `produces` global ou par opération, et un type de média `;charset=utf-8` : tout en Swagger 2.0, tout muet sur les réponses. En OpenAPI 3.0, le changement de type a été signalé avec un objet direct, un tableau et un `$ref`. oasdiff 1.45.0 est sorti le 14 décembre 2026. Ses notes de version ne mentionnent pas ce cas. Il a été lancé ensuite, sans que la date ait été notée, sur deux entrées : la paire TMF620 donne les mêmes 278 (216 `request-parameter-property-type-specialized`, 62 `request-parameter-property-removed`, aucun côté réponse), et la paire Swagger 2.0 minimale ci-dessus donne toujours « No breaking changes to report ». Les variantes tableau, `$ref`, `produces` et charset n'ont pas été relancées avec la 1.45.0.

Deux détails pratiques relevés en chemin. Sans `--fail-on`, oasdiff rend le code 0 même lorsqu'il affiche une erreur. Et il signale correctement les changements de requête en Swagger 2.0 : ses 278 viennent de là.

## Une différence de politique, pas de lecture

Dans la paire OpenAPI 3.0, `note` est un champ de réponse facultatif qui disparaît. oasdiff le classe `info` (`response-optional-property-removed`) et ne le compte pas comme cassant. Sentinel le signale en D005 et rend le code 1. Les deux positions se défendent : un client qui ignore les champs facultatifs inconnus ou absents s'en sort, un client avec un modèle généré peut échouer. Pour couper D005, utilisez `--ignore D005` ([désactiver une règle](../README.fr.md#désactiver-une-règle)).

## Ce que Sentinel fait en moins

- Il ne compare pas `format` (172 des 278 d'oasdiff), `nullable`, `pattern`, `const` ni les bornes numériques.
- Il ne lit pas les variantes `oneOf` et `anyOf` ([détails](rules/variants.fr.md)).
- Il ne connaît rien des autres contrôles qu'oasdiff cite dans ses notes de version, par exemple les objets fermés par `additionalProperties: false` ou les webhooks. Ils n'ont pas été testés ici, dans un sens ni dans l'autre.

## Ce que cela suggère, et ce que cela n'établit pas

Pour des descriptions Swagger 2.0, les règles de réponse de Sentinel couvrent ce que les versions 1.44.0 et 1.45.0 d'oasdiff n'ont pas signalé sur ces fichiers. Pour les corps de requête, oasdiff couvre davantage (`format`). Les deux peuvent tourner côte à côte dans un pipeline. Convertir un fichier Swagger 2.0 en OpenAPI 3.0 avant oasdiff pourrait combler l'écart sur les réponses ; ce n'a pas été testé.

Une paire de fichiers, une version de chaque outil, un jour. Cela ne dit pas quel outil est meilleur sur votre API, et un oasdiff plus récent peut se comporter autrement.

## La rejouer

```bash
python tools/replay_reference.py        # télécharge les deux fichiers TMF620 dans build/reference/
oasdiff breaking build/reference/TMF620-ProductCatalog-v4.0.0.swagger.json build/reference/TMF620-ProductCatalog-v4.1.0.swagger.json -f json
```

La première commande confirme aussi les 174 constats de Sentinel. Pour oasdiff, comptez les entrées par `id` : 216 `request-parameter-property-type-specialized` et 62 `request-parameter-property-removed`.
