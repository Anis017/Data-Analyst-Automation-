# analyste-local

Première version locale d’un assistant d’analyse de données avec le [Mistral Agents SDK](https://docs.mistral.ai/studio/agents/overview).

Cet MVP fonctionne avec des fichiers CSV situés sur votre PC. Il n’utilise ni sandbox ni exécution de code arbitraire : le modèle ne peut appeler que les outils Python fixes définis dans `main.py`.

## Outils disponibles

- `load_csv` : charge un CSV depuis `DATA_DIR` et retourne un résumé qualité ;
- `describe_columns` : décrit les types, valeurs manquantes, valeurs uniques et exemples ;
- `filter_rows` : filtre les lignes avec des opérateurs de comparaison ou de contenu ;
- `clear_filter` : recharge toutes les lignes ;
- `aggregate_by_group` : calcule `sum`, `avg`, `min`, `max` ou `count` par groupe ;
- `create_report` : produit un rapport Markdown de qualité et de description des colonnes.

## Prérequis

- Python 3.12 ou supérieur ;
- [uv](https://docs.astral.sh/uv/getting-started/installation/) ;
- le [CLI Mistral](https://docs.mistral.ai/studio/mistral-cli#install) ;
- une clé API Mistral avec un quota actif, configurée localement dans `.env` ou dans votre shell.

Ne communiquez jamais votre clé API dans une conversation et ne la commitez pas. `.env` est déjà exclu par `.gitignore`.

## Utilisation locale

Depuis ce dossier :

```bash
mkdir -p data
cp examples/exemple.csv data/exemple.csv
export DATA_DIR="$PWD/data"
uv run agents info
uv run agents chat
```

Si vous utilisez `.env`, ajoutez-y `MISTRAL_API_KEY` et lancez plutôt :

```bash
uv run --env-file .env agents chat
```

Dans le chat, vous pouvez par exemple demander :

```text
Charge le fichier exemple.csv
Quelles sont les colonnes et leurs types ?
Filtre les lignes où departement est Paris
Quelle est la somme des salaires par nom ?
Crée un rapport Markdown
```

`DATA_DIR` peut pointer vers n’importe quel dossier local de votre choix. Seuls les fichiers `.csv` situés dans ce dossier peuvent être lus.

## Tests

```bash
uv run python -m unittest discover -s tests -v
```

## Limites du MVP

- le fichier courant est conservé en mémoire pendant le processus de chat local ;
- les jointures, le nettoyage avancé, les visualisations et les tâches planifiées ne sont pas encore implémentés ;
- ce MVP est prévu pour un usage personnel en local, pas pour un service multi-utilisateurs.
