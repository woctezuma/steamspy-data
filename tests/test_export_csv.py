from __future__ import annotations

import csv
import io
import tempfile
import unittest
from pathlib import Path

from scripts.common import DataError, FIELDS, load_snapshot
from scripts.export_csv import export_snapshot, render_csv
from tests.helpers import make_entry, write_test_snapshot


class ExportCsvTests(unittest.TestCase):
    def test_render_csv_sorts_rows_and_escapes_values(self) -> None:
        data = {
            "10": make_entry(10),
            "2": make_entry(2, name="Two, too", price=None),
        }

        rows = list(csv.reader(io.StringIO(render_csv(data))))

        self.assertEqual(rows[0], list(FIELDS))
        self.assertEqual([rows[1][0], rows[2][0]], ["2", "10"])
        self.assertEqual(rows[1][FIELDS.index("name")], "Two, too")
        self.assertEqual(rows[1][FIELDS.index("price")], "")

    def test_export_check_detects_stale_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            snapshot_dir = write_test_snapshot(
                root / "data",
                "2025-01-01",
                [(0, {"1": make_entry(1)})],
            )
            snapshot = load_snapshot(snapshot_dir)
            output_path = export_snapshot(snapshot, root / "exports")
            export_snapshot(snapshot, root / "exports", check=True)

            output_path.write_text("stale\n", encoding="utf8")
            with self.assertRaisesRegex(DataError, "is stale"):
                export_snapshot(snapshot, root / "exports", check=True)


if __name__ == "__main__":
    unittest.main()
