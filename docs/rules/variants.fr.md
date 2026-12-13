# oneOf et anyOf

[English version](variants.md)

`diff` ne compare pas les variantes `oneOf` ni `anyOf`. Cette page précise ce que cela implique, car le résultat est tantôt un silence, tantôt un constat. `allOf` est un autre cas : ses branches sont fusionnées en un seul schéma, comparé comme n'importe quel objet.

## Ce qui se passe aujourd'hui

| Changement | Résultat | Pourquoi |
|---|---|---|
| Un champ change de type, disparaît ou gagne une valeur à l'intérieur d'une variante | rien n'est signalé | les champs sous `oneOf`/`anyOf` ne sont pas lus |
| Une variante est retirée ou ajoutée | rien n'est signalé | même raison |
| Un champ passe de l'objet lui-même à une variante | D005 (réponse) ou D007 (requête) | le champ disparaît de la partie lue |
| Un schéma devient un `oneOf` sans `type` propre | pas de D006 | son type est lu comme inconnu (`?`), et D006 ignore les types inconnus |

Les deux lignes « rien n'est signalé » sont figées par des tests dans `tests/test_diff_rules.py` (classe `VariantTests`) : le jour où les variantes seront comparées, ces tests échoueront et cette page devra changer avec eux.

## Exemple

```yaml
# ancienne version : un objet simple
schema:
  type: object
  properties:
    a: {type: string}
```

```yaml
# nouvelle version : le même champ, dans un anyOf
schema:
  anyOf:
    - type: object
      properties:
        a: {type: string}
```

```text
$ openapi-sentinel --lang fr diff old.yaml new.yaml
RUPTURE D005 POST /x: champ de réponse supprimé : 200 a
```

Pour la plupart des appelants, le champ est toujours là : lisez ce constat comme « à vérifier », pas comme une suppression.

## Pourquoi ne pas comparer les variantes

Apparier les variantes de deux versions n'a pas de réponse exacte. Elles n'ont pas de nom, leur ordre peut changer, et le discriminateur est facultatif. Toute règle d'appariement devinerait, et une supposition dans un contrôle de rupture produit soit du bruit, soit une fausse assurance. Tant qu'aucune règle ne s'explique en une phrase et ne se teste dans les deux sens, l'outil reste muet et le dit ici.

## En attendant

Relisez à la main les changements de `oneOf`/`anyOf` dans la pull request : cherchez `oneOf`, `anyOf` et `discriminator` dans le diff de la description. Les packs de règles ([extension](../extending.fr.md)) ajoutent des contrôles à `lint` seulement, pas à `diff`.
