from __future__ import annotations

import csv
import os
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from mistralai import agents


@dataclass
class CsvData:
    file_name: str
    columns: list[str]
    rows: list[dict[str, str]]
    current_rows: list[dict[str, str]]
    filter_description: str | None = None


_current_data: CsvData | None = None


def _data_dir() -> Path:
    return Path(os.environ.get("DATA_DIR", "data")).expanduser().resolve()


def _resolve_csv(file_name: str) -> Path:
    data_dir = _data_dir()
    candidate = (data_dir / Path(file_name).expanduser()).resolve()
    if not candidate.is_relative_to(data_dir):
        raise agents.ToolError("Le fichier doit rester dans le dossier DATA_DIR.")
    if candidate.suffix.lower() != ".csv":
        raise agents.ToolError("Seuls les fichiers .csv sont acceptés.")
    if not candidate.is_file():
        raise agents.ToolError(f"Fichier introuvable : {file_name}")
    return candidate


def _read_rows(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        sample = handle.read(4096)
        handle.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
        except csv.Error:
            dialect = csv.excel
        reader = csv.DictReader(handle, dialect=dialect)
        if not reader.fieldnames:
            raise agents.ToolError("Le CSV ne contient pas de ligne d'en-tête.")
        columns = [name.strip() for name in reader.fieldnames]
        if any(not name for name in columns):
            raise agents.ToolError("Le CSV contient une colonne sans nom.")
        if len(set(columns)) != len(columns):
            raise agents.ToolError("Le CSV contient des noms de colonnes dupliqués.")
        reader.fieldnames = columns
        rows = []
        for row in reader:
            if None in row:
                raise agents.ToolError("Une ligne contient plus de valeurs que d'en-têtes.")
            clean_row = {column: (row.get(column) or "").strip() for column in columns}
            if any(clean_row.values()):
                rows.append(clean_row)
    return columns, rows


def _as_float(value: str) -> float | None:
    normalized = value.replace("\u00a0", "").replace(" ", "").replace(",", ".")
    try:
        return float(normalized)
    except ValueError:
        return None


def _is_int(value: str) -> bool:
    try:
        int(value)
        return True
    except ValueError:
        return False


def _is_date(value: str) -> bool:
    try:
        date.fromisoformat(value)
        return True
    except ValueError:
        return False


def _infer_type(values: list[str]) -> str:
    non_empty = [value for value in values if value]
    if not non_empty:
        return "text"
    if all(_is_int(value) for value in non_empty):
        return "integer"
    if all(_as_float(value) is not None for value in non_empty):
        return "number"
    if all(_is_date(value) for value in non_empty):
        return "date"
    return "text"


def _require_data() -> CsvData:
    if _current_data is None:
        raise agents.ToolError("Chargez d'abord un fichier CSV avec load_csv.")
    return _current_data


def _require_column(data: CsvData, column: str) -> None:
    if column not in data.columns:
        available = ", ".join(data.columns)
        raise agents.ToolError(f"Colonne inconnue : {column}. Colonnes disponibles : {available}")


def _quality(data: CsvData) -> tuple[int, int]:
    missing = sum(1 for row in data.rows for value in row.values() if not value)
    unique_rows = {tuple(row[column] for column in data.columns) for row in data.rows}
    return missing, len(data.rows) - len(unique_rows)


def _column_description(data: CsvData) -> list[dict]:
    description = []
    for column in data.columns:
        values = [row[column] for row in data.rows]
        non_empty = [value for value in values if value]
        description.append(
            {
                "column": column,
                "type": _infer_type(non_empty),
                "missing": len(values) - len(non_empty),
                "unique": len(set(non_empty)),
                "samples": non_empty[:3],
            }
        )
    return description


def _matches(cell: str, operator: str, value: str) -> bool:
    if operator == "contains":
        return value.casefold() in cell.casefold()
    if operator in {"equals", "not_equals"}:
        left_number = _as_float(cell)
        right_number = _as_float(value)
        if left_number is not None and right_number is not None:
            equal = left_number == right_number
        else:
            equal = cell == value
        return equal if operator == "equals" else not equal
    left_number = _as_float(cell)
    right_number = _as_float(value)
    if left_number is None or right_number is None:
        raise agents.ToolError(f"L'opérateur {operator} nécessite des valeurs numériques.")
    if operator == "greater_than":
        return left_number > right_number
    if operator == "less_than":
        return left_number < right_number
    if operator == "greater_or_equal":
        return left_number >= right_number
    return left_number <= right_number


def _clean_number(value: float | int) -> int | float:
    if isinstance(value, float):
        if value.is_integer():
            return int(value)
        return round(value, 6)
    return value


@agents.tool(model_access="direct")
def load_csv(file_name: str) -> dict:
    """Charge un fichier CSV depuis DATA_DIR et retourne son résumé qualité."""
    global _current_data
    path = _resolve_csv(file_name)
    columns, rows = _read_rows(path)
    _current_data = CsvData(path.name, columns, rows, list(rows))
    missing, duplicates = _quality(_current_data)
    return {
        "file": path.name,
        "rows": len(rows),
        "columns": columns,
        "missing_values": missing,
        "duplicate_rows": duplicates,
    }


@agents.tool(model_access="direct")
def describe_columns() -> list[dict]:
    """Décrit les colonnes du CSV courant : type, valeurs manquantes, uniques et exemples."""
    return _column_description(_require_data())


@agents.tool(model_access="direct")
def filter_rows(column: str, operator: str, value: str) -> dict:
    """Filtre les lignes courantes. Opérateurs : equals, not_equals, contains, greater_than, less_than, greater_or_equal, less_or_equal."""
    data = _require_data()
    _require_column(data, column)
    allowed = {
        "equals",
        "not_equals",
        "contains",
        "greater_than",
        "less_than",
        "greater_or_equal",
        "less_or_equal",
    }
    if operator not in allowed:
        raise agents.ToolError(f"Opérateur inconnu : {operator}")
    matched = [row for row in data.current_rows if _matches(row[column], operator, value)]
    condition = f"{column} {operator} {value}"
    data.filter_description = (
        condition if data.filter_description is None else f"({data.filter_description}) ET ({condition})"
    )
    data.current_rows = matched
    return {
        "matched_rows": len(matched),
        "total_rows": len(data.rows),
        "rows": matched[:20],
        "truncated": len(matched) > 20,
    }


@agents.tool(model_access="direct")
def clear_filter() -> dict:
    """Supprime les filtres courants et recharge toutes les lignes du CSV."""
    data = _require_data()
    data.current_rows = list(data.rows)
    data.filter_description = None
    return {"rows": len(data.current_rows)}


@agents.tool(model_access="direct")
def aggregate_by_group(group_column: str, value_column: str, aggregation: str = "sum") -> list[dict]:
    """Agrège une colonne par groupe sur les lignes courantes. Agregations : sum, avg, min, max, count."""
    data = _require_data()
    _require_column(data, group_column)
    _require_column(data, value_column)
    if aggregation not in {"sum", "avg", "min", "max", "count"}:
        raise agents.ToolError(f"Agrégation inconnue : {aggregation}")
    groups: dict[str, list[dict[str, str]]] = {}
    for row in data.current_rows:
        groups.setdefault(row[group_column], []).append(row)
    results = []
    for group, rows in groups.items():
        values = [row[value_column] for row in rows if row[value_column]]
        if aggregation == "count":
            result: float | int = len(values)
        else:
            numbers = []
            for value in values:
                number = _as_float(value)
                if number is None:
                    raise agents.ToolError(
                        f"La colonne {value_column} contient une valeur non numérique : {value}"
                    )
                numbers.append(number)
            if not numbers:
                raise agents.ToolError(f"Aucune valeur numérique dans {value_column} pour le groupe {group}")
            if aggregation == "sum":
                result = sum(numbers)
            elif aggregation == "avg":
                result = sum(numbers) / len(numbers)
            elif aggregation == "min":
                result = min(numbers)
            else:
                result = max(numbers)
        results.append(
            {
                "group": group or "(vide)",
                "value": _clean_number(result),
                "row_count": len(rows),
            }
        )
    return sorted(results, key=lambda item: item["group"])


@agents.tool(model_access="direct")
def create_report() -> str:
    """Crée un rapport Markdown du CSV courant avec qualité et description des colonnes."""
    data = _require_data()
    missing, duplicates = _quality(data)
    lines = [
        f"# Rapport CSV — {data.file_name}",
        "",
        f"- Lignes totales : {len(data.rows)}",
        f"- Lignes actuellement filtrées : {len(data.current_rows)}",
        f"- Filtre : {data.filter_description or 'aucun'}",
        "",
        "## Qualité",
        f"- Valeurs manquantes : {missing}",
        f"- Lignes dupliquées : {duplicates}",
        "",
        "## Colonnes",
        "| Colonne | Type | Manquantes | Uniques |",
        "| --- | --- | ---: | ---: |",
    ]
    for column in _column_description(data):
        lines.append(
            f"| {column['column']} | {column['type']} | {column['missing']} | {column['unique']} |"
        )
    return "\n".join(lines)


model = os.environ.get("OLLAMA_MODEL", "llama3.2")
completion = {
    "type": "ollama",
    "model": model,
    "base_url": os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434"),
}

agent = agents.Agent(
    model=model,
    completion=completion,
    name="analyste-local",
    instructions=(
        "Tu es un analyste de données local. Réponds en français. "
        "Utilise exclusivement les outils fournis pour charger et analyser les CSV. "
        "Ne donne jamais de résultat chiffré sans avoir utilisé un outil. "
        "Après load_csv, utilise describe_columns avant de filtrer ou d'agréger. "
        "Signale les erreurs au lieu d'inventer des données."
    ),
    tools=[load_csv, describe_columns, filter_rows, clear_filter, aggregate_by_group, create_report],
    builtins=agents.Builtins.none(),
)
