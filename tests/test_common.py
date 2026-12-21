from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scripts.common import (
    DataError,
    load_pages,
    merge_pages,
    validate_entry,
    write_json,
)
from tests.helpers import make_entry


class CommonTests(unittest.TestCase):
    def test_merge_pages_collapses_identical_duplicates(self) -> None:
        first = make_entry(1)
        second = make_entry(2)
        aggregate, row_count, duplicate_count = merge_pages(
            [(0, {"1": first}), (1, {"1": first.copy(), "2": second})]
        )

        self.assertEqual(aggregate, {"1": first, "2": second})
        self.assertEqual(row_count, 3)
        self.assertEqual(duplicate_count, 1)

    def test_merge_pages_rejects_conflicting_duplicates(self) -> None:
        first = make_entry(1)
        changed = make_entry(1, name="Changed")

        with self.assertRaisesRegex(DataError, "Conflicting duplicate App ID 1"):
            merge_pages([(0, {"1": first}), (1, {"1": changed})])

    def test_load_pages_uses_numeric_contiguous_order(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            snapshot_dir = Path(temp_dir)
            for page_number in range(11):
                write_json(
                    snapshot_dir / "pages" / f"page_{page_number}.json", {}
                )

            pages = load_pages(snapshot_dir)
            self.assertEqual([number for number, _ in pages], list(range(11)))

            (snapshot_dir / "pages" / "page_2.json").unlink()
            with self.assertRaisesRegex(DataError, "must be contiguous"):
                load_pages(snapshot_dir)

    def test_validate_entry_accepts_nullable_price_fields(self) -> None:
        entry = make_entry(1, price=None, initialprice=None, discount=None)
        validate_entry("1", entry, "test")

    def test_validate_entry_rejects_missing_fields(self) -> None:
        entry = make_entry(1)
        del entry["name"]

        with self.assertRaisesRegex(DataError, "missing fields: name"):
            validate_entry("1", entry, "test")


if __name__ == "__main__":
    unittest.main()
