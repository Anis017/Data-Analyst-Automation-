# analyste-local

Analyseur CSV hors ligne pour votre PC, sans modèle IA, sans clé API et sans dépendance Python externe. Il utilise uniquement la bibliothèque standard de Python.

## Prérequis

- Python 3.12 ou supérieur.

Aucune clé API, aucun compte Mistral et aucun serveur Ollama ne sont nécessaires.

## Commandes

Lancez l’interface interactive :

```bash
python main.py
```

Puis utilisez :

```text
load <fichier.csv>
describe
filter <colonne> <operateur> <valeur>
clear
aggregate <colonne_groupe> <colonne_valeur> [sum|avg|min|max|count]
report
quit
```

Opérateurs de filtrage : `equals`, `not_equals`, `contains`, `greater_than`, `less_than`, `greater_or_equal`, `less_or_equal`.

Le fichier chargé et les filtres sont conservés pendant toute la session interactive. Pour enchaîner plusieurs analyses, lancez `python main.py` une seule fois, puis saisissez les commandes les unes après les autres.

## Préparation du fichier exemple

### PowerShell sous Windows

Depuis le dossier `analyste-local/` :

```powershell
New-Item -ItemType Directory -Force data | Out-Null
Copy-Item -Force examples/exemple.csv data/exemple.csv
$env:DATA_DIR = Join-Path (Get-Location).Path 'data'
python main.py
```

### Bash sous macOS ou Linux

Depuis le dossier `analyste-local/` :

```bash
mkdir -p data
cp examples/exemple.csv data/exemple.csv
export DATA_DIR="$PWD/data"
python main.py
```

`DATA_DIR` peut pointer vers n’importe quel dossier local. Seuls les fichiers `.csv` situés dans ce dossier peuvent être lus. Par exemple, placez `ventes.csv` dans `data/` puis lancez `load ventes.csv`.

## Tests

```bash
python -m unittest discover -s tests -v
```

## Limites du MVP

- l’interface utilise des commandes structurées, pas de langage naturel libre ;
- le fichier courant est conservé en mémoire pendant la session ;
- les jointures, le nettoyage avancé, les visualisations et les tâches planifiées ne sont pas encore implémentés ;
- ce MVP est prévu pour un usage personnel en local, pas pour un service multi-utilisateurs.
