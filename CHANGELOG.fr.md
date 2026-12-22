# Historique

## Non publié

- `lint` accepte plusieurs fichiers, des dossiers et des motifs, avec `--exclude`. La sortie pour un seul fichier ne change pas. Une exécution qui ne contrôle rien sort avec le code 2.
- `.pre-commit-hooks.yaml` définit le hook `openapi-sentinel-lint`. Le hook n'a pas été essayé avec pre-commit lui-même. 100 tests.

## 0.3.0

- Les rapports et les messages d'erreur sont écrits en UTF-8, y compris redirigés sous Windows. Avant, les rapports en français sortaient dans la page de codes du système (fichiers JSON et SARIF invalides), et un chemin contenant des caractères hors de cette page arrêtait l'exécution avec le code 2.
- `--version` affiche la version installée.
- La distribution source n'embarque plus `tests/`, qui ne pouvaient pas tourner sans les fixtures et les outils du dépôt.
- `docs/comparison.fr.md` (EN/FR) : oasdiff 1.45.0 a été lancé sur la paire TMF620 et sur la paire Swagger 2.0 minimale ; les deux donnent le même résultat que la 1.44.0. La page ne dit plus qu'il n'a pas été lancé. Les variantes tableau, `$ref`, `produces` et charset n'ont pas été répétées. Documentation seulement.
- Empaquetage : la licence est maintenant l'expression SPDX `Apache-2.0`, avec `license-files` pour `LICENSE` et `NOTICE.md`, ce qui supprime l'avertissement du build sur l'ancienne table de licence. Demande `setuptools>=77`. Les métadonnées construites affichent `License-Expression: Apache-2.0` ; `twine check --strict` passe.
- Action GitHub composite pour lint/diff et rapports SARIF, avec environnement Python isolé et contrôle des chemins du workspace.
- Tests du runner et workflow d’intégration Ubuntu/Windows ; guide EN/FR avec exemples fixés à un commit.
- `tools/replay_reference.py` rejoue la comparaison TMF620 4.0.0 vers 4.1.0 et la confronte à une liste enregistrée de 108 constats ; la page des conventions donne maintenant la répartition exacte (32 D005, 76 D006, dont 44 dans des corps de requête) au lieu de les présenter tous comme des champs de réponse. 55 tests.
- Trois règles `diff` : entrée de requête supprimée (D007), champ de réponse devenu facultatif (D008), valeurs d'énumération modifiées (D009 : une valeur de requête qui n'est plus acceptée ou une restriction nouvelle ; une valeur de réponse qui peut désormais arriver ou une énumération retirée). Une position documentée et testée sur `oneOf`/`anyOf`. Le rejeu TMF620 donne maintenant 174 constats (62 D007, 4 D008 ; D005 et D006 inchangés). Le corpus de mutations se termine désormais sur 2 370 appels en code 1 au lieu de 1 950. 80 tests.
- `--ignore RÈGLES` (et l'entrée `ignore` de l'Action) écarte des règles du rapport et du code de sortie, pour `lint` comme pour `diff`. 88 tests.
- Une page par règle dans `docs/rules/` (EN/FR) pour S001–S008 et D001–D006, avec un exemple de sortie, les faux positifs connus et la façon de désactiver la règle, plus un index. Un test vérifie que chaque règle a ses deux pages et que leurs liens aboutissent. 90 tests.
- `docs/comparison.fr.md` (EN/FR) : une comparaison mesurée avec oasdiff 1.44.0 sur TMF620 4.0.0 vers 4.1.0. oasdiff signale 278 changements côté requête et aucun côté réponse sur ces fichiers Swagger 2.0 ; Sentinel en signale 174. Documentation seulement.

[English version](CHANGELOG.md)

## 0.2.1

Ajout d'un contrôle de robustesse déterministe : 3 000 mutations des fixtures et 9 000 appels CLI couvrant lint, diff dans les deux sens, les quatre formats et les deux langues. Il supprime des clés, remplace des valeurs, duplique des éléments de liste, vide des objets et tronque le JSON ; il exige des erreurs lisibles sans traceback. Aucune exception non gérée trouvée dans ce corpus. Voir la [couverture des mutations](docs/mutations.fr.md).

Réutilisation du parseur CLI et des URI par rapport ; émission du SARIF sans indentation en conservant sa structure JSON.

## 0.2.0

Ajout de la sortie SARIF 2.1.0 pour lint et diff, avec messages traduits, descriptions de règles en anglais, URI de fichiers et localisations logiques. Les codes de sortie restent inchangés. Les deux README contiennent un exemple de téléversement à copier. 38 tests.

## 0.1.2

Corrections issues d'une revue indépendante, reproduites avant correction : diff compare les types scalaires, les éléments de tableaux, les types racines des réponses, les valeurs des dictionnaires (`additionalProperties`), chaque type de média, les schémas des paramètres OpenAPI 3, les opérations `trace`, les corps de requête devenus obligatoires et les champs imbriqués devenus obligatoires. L'ordre des branches `allOf` ne change plus les champs obligatoires. S003 compare les noms d'en-têtes sans tenir compte de la casse. Les `parameters`/`responses` mal formés produisent un message lisible et le code 2. `--lang fr` traduit aussi les libellés des rapports. 28 tests.

## 0.1.1

Diff compare désormais les propriétés imbriquées des objets et les éléments des réponses en tableau ; la version 0.1.0 ne comparait que les champs de premier niveau des objets seuls. Les nouvelles entrées obligatoires ne sont signalées que pour les champs de premier niveau du corps. 20 tests.

## 0.1.0

Première version publique : huit contrôles de conventions (lint), six contrôles de rupture (diff), messages en anglais et français, sorties texte/JSON/Markdown, point d'entrée pour les extensions de règles. 18 tests.
