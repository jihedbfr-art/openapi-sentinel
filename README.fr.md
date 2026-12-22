<p align="center">
  <img src="assets/jihedailabs-logo.svg" alt="JihedAiLabs" width="120" height="120">
</p>

# openapi-sentinel

[English version](README.md)

Vérifie une description OpenAPI/Swagger au regard des habitudes des API REST de type télécom, et liste les changements entre deux versions qui casseraient les appelants existants. Hors ligne, sans compte, sans dépendance, sans IA obligatoire.

> Projet indépendant. Sans affiliation, approbation ni certification de TM Forum ni d'aucun organisme de normalisation. Réussir ces contrôles ne dit rien de la conformité à une spécification.

## Pourquoi cet outil

Les descriptions publiques d'Open API télécom se ressemblent beaucoup : mêmes paramètres de pagination, mêmes en-têtes de comptage, entités qui portent `id`, `href` et `@type`, point `/hub` pour les notifications. Les équipes qui publient leurs propres API dans ce style s'en écartent sans le voir, et un champ renommé ou supprimé casse les consommateurs en silence. L'outil transforme ces habitudes en contrôles que l'on lance en une minute, et indique dans quels fichiers publics l'habitude a été observée ([docs/conventions.fr.md](docs/conventions.fr.md)).

## Démarrage rapide

Python 3.10 ou plus. Rien à installer pour l'essayer depuis un clone :

```bash
git clone https://github.com/jihedbfr-art/openapi-sentinel.git
cd openapi-sentinel
PYTHONPATH=src python -m openapi_sentinel --lang fr lint fixtures/offer-api-weak.json
PYTHONPATH=src python -m openapi_sentinel --lang fr diff fixtures/offer-api-v1.json fixtures/offer-api-v2.json
```

Ou installez-le (`pip install .` dans le clone, ou `pip install "git+https://github.com/jihedbfr-art/openapi-sentinel.git"` sans clone) et utilisez la commande `openapi-sentinel`. Aucun paquet n'est encore publié sur un index de paquets. Le JSON fonctionne tel quel ; le YAML demande `pip install pyyaml`.

Options : `--lang en|fr` (messages et libellés du rapport ; `--help` reste en anglais), `--format text|json|md|sarif`, `--ignore RÈGLES` (voir plus bas), `--version`, et pour `lint` `--fail-on error|warn|never` (défaut `error`). Codes de sortie : `lint` renvoie `0` quand aucun constat n'atteint le niveau `--fail-on` (des avertissements et infos peuvent quand même s'afficher) et `1` sinon ; `diff` renvoie `0` sans rupture et `1` sinon ; `2` signifie entrée illisible ou mal formée.

### Désactiver une règle

`--ignore` prend des identifiants de règles séparés par des virgules et peut être répété. Les constats écartés disparaissent de tous les formats de sortie et ne comptent plus pour le code de sortie :

```bash
PYTHONPATH=src python -m openapi_sentinel --ignore S006,S008 lint fixtures/offer-api-weak.json
PYTHONPATH=src python -m openapi_sentinel --ignore D005 diff fixtures/offer-api-v1.json fixtures/offer-api-v2.json
```

La casse ne compte pas et tout préfixe est accepté : les identifiants des packs de règles fonctionnent aussi. Une valeur qui n'est pas une liste d'identifiants (`all`, `S-001`, chaîne vide) est refusée avec le code 2. Un identifiant qui ne correspond à rien n'est pas signalé : vérifiez l'orthographe. Il n'y a pas de fichier de configuration ; laissez l'option dans le script ou le workflow qui lance le contrôle, là où les relecteurs la voient. Pour `lint`, `--fail-on never` est l'autre moyen de garder les constats visibles sans faire échouer.

## Plusieurs fichiers et pre-commit

`lint` accepte plusieurs chemins. Un dossier est parcouru à la recherche de `*.json`, `*.yaml` et `*.yml`, un motif entre guillemets comme `'apis/**/*.json'` est développé par l'outil, et `--exclude MOTIF` (répétable, après `lint`) écarte des fichiers. La sortie est triée par chemin et nomme le fichier dès qu'il y en a plusieurs. Un fichier rencontré en parcourant un dossier et qui n'est pas une description OpenAPI/Swagger est ignoré, avec un avertissement sur stderr. Cela vaut aussi pour une description cassée : citez le fichier explicitement s'il doit être contrôlé, il échoue alors avec le code 2. Une exécution qui n'a rien contrôlé sort aussi avec le code 2. `diff` prend toujours exactement deux fichiers.

En hook [pre-commit](https://pre-commit.com), un exemple à copier dans votre propre `.pre-commit-config.yaml` :

```yaml
repos:
  - repo: https://github.com/jihedbfr-art/openapi-sentinel
    rev: COMMIT_SHA
    hooks:
      - id: openapi-sentinel-lint
        args: [--fail-on, warn]
```

Remplacez `COMMIT_SHA` par le commit (ou le tag de version) à fixer. Par défaut, le hook ne regarde que les fichiers JSON et YAML dont le nom contient `openapi` ou `swagger` ; réglez `files:` selon les vôtres.

## Action GitHub

Lancer lint ou diff dans une PR avec un rapport SARIF : [exemples complets et limites](docs/github-action.fr.md). L’Action proposée conserve l’échec sur les constats et fournit des sorties pour conserver le rapport. Les exemples sont fixés à un commit ; aucun tag stable ni publication Marketplace n’est annoncé.

## Rapports SARIF

Placez `--format sarif` avant `lint` ou `diff` pour écrire du JSON SARIF 2.1.0 sur la sortie standard :

```bash
PYTHONPATH=src python -m openapi_sentinel --format sarif lint fixtures/offer-api-weak.json > results.sarif
PYTHONPATH=src python -m openapi_sentinel --lang fr --format sarif diff fixtures/offer-api-v1.json fixtures/offer-api-v2.json > changes.sarif
```

Le rapport contient les descriptions de toutes les règles internes en anglais et un résultat par constat, avec les messages dans la langue demandée. `error`, `warn` et `info` deviennent `error`, `warning` et `note` ; chaque résultat de diff porte le niveau `error`. Sans constat, le tableau `results` est vide. Les codes de sortie et `--fail-on` gardent leur sens actuel.

Les localisations contiennent une URI de fichier encodée et le chemin logique du constat, sans numéro de ligne inventé. Les fichiers dans le répertoire courant ont un chemin relatif ; les fichiers externes conservent une URI absolue. Lancez la commande à la racine du dépôt pour un téléversement portable. Les chemins, opérations, réponses, champs de réponse et entrées de requête supprimés pointent vers l'ancien fichier ; les nouvelles obligations, les types modifiés, les champs devenus facultatifs et les changements d'énumération vers le nouveau. Conservez les deux descriptions dans le checkout pour téléverser un diff. Les règles externes reçoivent une description générique en anglais et gardent leurs propres messages de résultat.

Voici un **fragment de job à copier**, pas un workflow installé. Il suppose Python 3.10+ et l'organisation des sources de ce dépôt ; adaptez le chemin d'entrée. Le téléversement reste exécuté après des constats (code 1), mais le contrôle reste en échec. Une erreur d'entrée (code 2) fait échouer le contrôle et empêche le téléversement. Pour un diff, utilisez la commande diff et une catégorie distincte comme `openapi-sentinel-diff`.

```yaml
permissions:
  contents: read
  security-events: write
steps:
  - uses: actions/checkout@v6
  - name: Check API
    id: sentinel
    shell: bash
    run: |
      status=0
      PYTHONPATH=src python -m openapi_sentinel --format sarif lint fixtures/offer-api-weak.json > results.sarif || status=$?
      echo "status=$status" >> "$GITHUB_OUTPUT"
      exit "$status"
  - name: Upload SARIF
    if: ${{ !cancelled() && (steps.sentinel.outputs.status == '0' || steps.sentinel.outputs.status == '1') }}
    uses: github/codeql-action/upload-sarif@v4
    with:
      sarif_file: results.sarif
      category: openapi-sentinel-lint
```

GitHub décrit l'action et les permissions requises dans [Téléverser un fichier SARIF](https://docs.github.com/en/code-security/how-tos/find-and-fix-code-vulnerabilities/integrate-with-existing-tools/upload-sarif-file) (consulté le 18 octobre 2026). La sortie suit le [schéma OASIS SARIF 2.1.0](https://docs.oasis-open.org/sarif/sarif/v2.1.0/os/schemas/sarif-schema-2.1.0.json) (consulté le 18 octobre 2026). La validation locale du schéma ne confirme pas l'acceptation par un service hébergé d'analyse de code ; aucun téléversement réel n'a été effectué pour ce changement.

## Ce qui est contrôlé

| Règle | Niveau | Contrôle |
|---|---|---|
| [S001](docs/rules/S001.fr.md) | erreur/avert. | chaque opération a un `operationId` unique |
| [S002](docs/rules/S002.fr.md) | avert. | le `GET` de collection accepte `fields`, `offset`, `limit` |
| [S003](docs/rules/S003.fr.md) | avert. | le 200 du `GET` de collection déclare `X-Total-Count` et `X-Result-Count` |
| [S004](docs/rules/S004.fr.md) | avert. | les schémas avec un `href` ont aussi `id` et `@type` (les charges de notification se terminant par `Event` sont ignorées) |
| [S005](docs/rules/S005.fr.md) | avert. | chaque opération déclare 400 et 500, plus 404 sur les chemins avec identifiant |
| [S006](docs/rules/S006.fr.md) | info | un point d'inscription `POST /hub` existe |
| [S007](docs/rules/S007.fr.md) | avert. | `info.version` est présent |
| [S008](docs/rules/S008.fr.md) | info | chaque opération a un résumé ou une description |

`diff` signale : chemin supprimé (D001), opération supprimée (D002), nouvelle entrée obligatoire (D003), réponse de succès supprimée (D004), champ de réponse supprimé (D005), type de champ modifié (D006), entrée de requête supprimée (D007), champ de réponse devenu facultatif (D008), valeurs d'énumération modifiées dans le sens qui gêne l'appelant (D009). Les ajouts ne sont pas signalés. Chaque règle a sa page, avec un exemple, ses limites et la façon de la désactiver : [docs/rules](docs/rules/README.fr.md).

## Limites

- Contrôles statiques du fichier de description uniquement. Rien n'est appelé : le comportement d'un service en marche n'est pas testé.
- Swagger 2.0 et OpenAPI 3.x sont lus ; seules les références `$ref` locales sont suivies.
- Les conventions sont des observations sur cinq fichiers publics, résumées dans [docs/conventions.fr.md](docs/conventions.fr.md). C'est un point de départ, pas une norme. Sur ces cinq mêmes fichiers, l'outil signale cinq schémas (`Addressable` deux fois, `EntityValue`, `Place`, `Service`) qui portent un `href` sans `@type`, et rien d'autre.
- `diff` compare les propriétés d'objets, y compris imbriquées (branches `allOf` fusionnées), pas les variantes `oneOf`/`anyOf` : un changement à l'intérieur d'une variante n'est pas signalé, et un champ déplacé dans une variante apparaît comme supprimé ([détails](docs/rules/variants.fr.md)). `nullable`, `format`, `pattern`, `const` et les bornes numériques ne sont pas comparés.
- Une comparaison mesurée avec oasdiff sur la paire TMF620, avec ce que chaque outil signale ou non : [docs/comparison.fr.md](docs/comparison.fr.md). C'est une paire de fichiers et une version de chaque outil, pas un classement.

## Tests

```bash
python -m unittest discover -s tests
```

100 tests, bibliothèque standard uniquement. Les jeux d'essai sont des API inventées dans `fixtures/`.

La comparaison TMF620 4.0.0 vers 4.1.0 citée dans [docs/conventions.fr.md](docs/conventions.fr.md#la-rejouer) se rejoue avec `python tools/replay_reference.py`. Il faut un accès réseau pour télécharger les deux fichiers publics ; les tests unitaires, eux, n'en ont pas besoin.

Voir la [couverture des mutations](docs/mutations.fr.md) pour la graine fixe, les 3 000 entrées, les 9 000 appels et les limites.

## Étendre

Des fonctions de règles peuvent être ajoutées de l'extérieur par le groupe de points d'entrée `openapi_sentinel.rule_packs` ; voir [docs/extending.fr.md](docs/extending.fr.md).

## Parcours d'étude

Les idées derrière ces contrôles sont expliquées, avec sources et exercices, dans le parcours d'étude bilingue [oda-learning-lab](https://github.com/jihedbfr-art/oda-learning-lab/blob/main/docs/fr/04-les-open-apis-en-pratique.md) (module 4).

## Licence et contact

Code : [Apache License 2.0](LICENSE). Des fonctions avancées peuvent être discutées sur demande : voir [COMMERCIAL.fr.md](COMMERCIAL.fr.md).

## Contrôles de distribution

[Contrôles de distribution](DISTRIBUTION.fr.md) — Construire et vérifier l’archive source et le wheel, puis exercer les commandes installées hors du checkout.

---

<p align="center">
  <img src="assets/jihedailabs-logo.svg" alt="JihedAiLabs" width="80" height="80"><br>
  <sub>Conçu et maintenu sous <b>JihedAiLabs</b>.</sub>
</p>
