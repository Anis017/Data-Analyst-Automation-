import os
import tempfile
import unittest
from pathlib import Path

import main


class CsvToolsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.previous_data_dir = os.environ.get("DATA_DIR")
        os.environ["DATA_DIR"] = self.temp_dir.name
        main._current_data = None
        Path(self.temp_dir.name, "employees.csv").write_text(
            "nom,departement,salaire,date_embauche\n"
            "Alice,Paris,1000,2024-01-15\n"
            "Bob,Lyon,2000,2023-06-01\n"
            "Alice,Paris,1500,2024-01-15\n"
            "Cara,,2500,2022-11-20\n",
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        main._current_data = None
        if self.previous_data_dir is None:
            os.environ.pop("DATA_DIR", None)
        else:
            os.environ["DATA_DIR"] = self.previous_data_dir
        self.temp_dir.cleanup()

    def test_load_and_describe(self) -> None:
        result = main.load_csv("employees.csv")
        self.assertEqual(result["rows"], 4)
        self.assertEqual(result["missing_values"], 1)
        columns = {column["column"]: column for column in main.describe_columns()}
        self.assertEqual(columns["salaire"]["type"], "integer")
        self.assertEqual(columns["departement"]["missing"], 1)
        self.assertEqual(columns["date_embauche"]["type"], "date")

    def test_filter_and_aggregate(self) -> None:
        main.load_csv("employees.csv")
        filtered = main.filter_rows("departement", "equals", "Paris")
        self.assertEqual(filtered["matched_rows"], 2)
        result = main.aggregate_by_group("nom", "salaire", "sum")
        self.assertEqual(result, [{"group": "Alice", "value": 2500, "row_count": 2}])

    def test_numeric_filter_and_clear(self) -> None:
        main.load_csv("employees.csv")
        filtered = main.filter_rows("salaire", "greater_than", "1200")
        self.assertEqual(filtered["matched_rows"], 3)
        self.assertEqual(main.clear_filter(), {"rows": 4})
        result = main.aggregate_by_group("departement", "salaire", "avg")
        self.assertEqual(
            result,
            [
                {"group": "(vide)", "value": 2500, "row_count": 1},
                {"group": "Lyon", "value": 2000, "row_count": 1},
                {"group": "Paris", "value": 1250, "row_count": 2},
            ],
        )

    def test_report(self) -> None:
        main.load_csv("employees.csv")
        report = main.create_report()
        self.assertIn("# Rapport CSV — employees.csv", report)
        self.assertIn("| salaire | integer | 0 | 4 |", report)

    def test_rejects_path_outside_data_dir(self) -> None:
        with self.assertRaises(main.CsvError):
            main.load_csv("../secret.csv")

    def test_requires_loaded_csv(self) -> None:
        with self.assertRaises(main.CsvError):
            main.describe_columns()

    def test_offline_commands(self) -> None:
        output = main.run_command("load employees.csv")
        self.assertIn("Fichier : employees.csv", output)
        output = main.run_command("describe")
        self.assertIn("salaire", output)
        output = main.run_command("filter departement equals Paris")
        self.assertIn("2 ligne(s) trouvée(s) sur 4", output)
        output = main.run_command("aggregate nom salaire sum")
        self.assertIn("Alice | 2500 | 2", output)
        self.assertIsNone(main.run_command("quit"))

    def test_help(self) -> None:
        self.assertIn("aggregate", main.run_command("help"))


if __name__ == "__main__":
    unittest.main()
