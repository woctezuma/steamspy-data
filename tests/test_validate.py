from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scripts.common import DataError, load_snapshot, read_json_object, write_json
from tests.helpers import make_entry, write_test_snapshot


class ValidateTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.data_root = Path(self.temp_dir.name)
        first = make_entry(1)
        self.snapshot_dir = write_test_snapshot(
            self.data_root,
            "2025-01-01",
            [
                (0, {"1": first}),
                (1, {"1": first.copy(), "2": make_entry(2)}),
            ],
        )

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_load_snapshot_checks_counts_and_aggregate(self) -> None:
        snapshot = load_snapshot(self.snapshot_dir)

        self.assertEqual(snapshot.unique_appid_count, 2)
        self.assertEqual(snapshot.page_count, 2)
        self.assertEqual(snapshot.row_count, 3)
        self.assertEqual(snapshot.duplicate_row_count, 1)

    def test_load_snapshot_rejects_stale_aggregate(self) -> None:
        aggregate_path = self.snapshot_dir / "steamspy.json"
        aggregate = read_json_object(aggregate_path)
        del aggregate["2"]
        write_json(aggregate_path, aggregate)

        with self.assertRaisesRegex(DataError, "does not match"):
            load_snapshot(self.snapshot_dir)

    def test_load_snapshot_rejects_stale_metadata(self) -> None:
        metadata_path = self.snapshot_dir / "metadata.json"
        metadata = read_json_object(metadata_path)
        metadata["row_count"] += 1
        write_json(metadata_path, metadata)

        with self.assertRaisesRegex(DataError, "incorrect row_count"):
            load_snapshot(self.snapshot_dir)


if __name__ == "__main__":
    unittest.main()
