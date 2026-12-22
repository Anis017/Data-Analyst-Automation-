# analyste-local

Première version locale d’un assistant d’analyse de données avec le [Mistral Agents SDK](https://docs.mistral.ai/studio/agents/overview) et **Ollama** pour un modèle open source exécuté sur votre PC.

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
- [Ollama](https://ollama.com/) installé, avec un modèle compatible avec les appels d’outils.

Exemple avec `llama3.2` :

```bash
ollama pull llama3.2
ollama serve
```

Laissez `ollama serve` actif dans un terminal. **Aucune clé API Mistral n’est nécessaire pour Ollama.**

## Configuration

- `DATA_DIR` : dossier contenant les CSV, par défaut `data` ;
- `OLLAMA_MODEL` : modèle Ollama, par défaut `llama3.2` ;
- `OLLAMA_BASE_URL` : adresse du serveur Ollama, par défaut `http://localhost:11434`.

## Utilisation locale

### PowerShell sous Windows

Depuis le dossier `analyste-local/` :

```powershell
New-Item -ItemType Directory -Force data | Out-Null
Copy-Item -Force examples/exemple.csv data/exemple.csv
$env:DATA_DIR = Join-Path (Get-Location).Path 'data'
$env:OLLAMA_MODEL = 'llama3.2'
$env:OLLAMA_BASE_URL = 'http://localhost:11434'
uv run agents info
uv run agents chat
```

### Bash sous macOS ou Linux

Depuis le dossier `analyste-local/` :

```bash
mkdir -p data
cp examples/exemple.csv data/exemple.csv
export DATA_DIR="$PWD/data"
export OLLAMA_MODEL="llama3.2"
export OLLAMA_BASE_URL="http://localhost:11434"
uv run agents info
uv run agents chat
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

- Ollama et le modèle doivent être installés sur votre PC ;
- le fichier courant est conservé en mémoire pendant le processus de chat local ;
- les jointures, le nettoyage avancé, les visualisations et les tâches planifiées ne sont pas encore implémentés ;
- ce MVP est prévu pour un usage personnel en local, pas pour un service multi-utilisateurs.
