from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.acquire import acquire_snapshot
from scripts.common import DataError, JsonObject
from tests.helpers import make_entry


class AcquireTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.output_root = Path(self.temp_dir.name)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_acquire_writes_valid_snapshot(self) -> None:
        first = make_entry(1)
        responses = [
            {"1": first},
            {"1": first.copy(), "2": make_entry(2)},
            {},
        ]
        requests = []

        def downloader(request: JsonObject) -> JsonObject:
            requests.append(request)
            return responses[len(requests) - 1]

        snapshot = acquire_snapshot(
            output_root=self.output_root,
            snapshot_date="2025-01-01",
            cooldown_seconds=0,
            downloader=downloader,
            downloaded_at="2025-01-01T00:00:00+00:00",
        )

        self.assertEqual(snapshot.unique_appid_count, 2)
        self.assertEqual(snapshot.row_count, 3)
        self.assertEqual(snapshot.duplicate_row_count, 1)
        self.assertEqual(snapshot.page_count, 2)
        self.assertEqual(
            requests,
            [
                {"request": "all", "page": "0"},
                {"request": "all", "page": "1"},
                {"request": "all", "page": "2"},
            ],
        )
        self.assertEqual(
            snapshot.metadata["downloaded_at"], "2025-01-01T00:00:00+00:00"
        )

    def test_acquire_rejects_existing_snapshot(self) -> None:
        snapshot_dir = self.output_root / "2025-01-01"
        snapshot_dir.mkdir(parents=True)

        with self.assertRaisesRegex(DataError, "already exists"):
            acquire_snapshot(
                output_root=self.output_root,
                snapshot_date="2025-01-01",
                downloader=lambda request: {},
            )

    def test_conflicting_duplicate_removes_partial_snapshot(self) -> None:
        responses = [
            {"1": make_entry(1)},
            {"1": make_entry(1, name="Changed")},
            {},
        ]

        def downloader(request: JsonObject) -> JsonObject:
            return responses[int(request["page"])]

        with self.assertRaisesRegex(DataError, "Conflicting duplicate"):
            acquire_snapshot(
                output_root=self.output_root,
                snapshot_date="2025-01-01",
                cooldown_seconds=0,
                downloader=downloader,
            )

        self.assertEqual(list(self.output_root.iterdir()), [])

    def test_acquire_sleeps_between_page_requests(self) -> None:
        responses = [{"1": make_entry(1)}, {}]
        sleeps = []

        def downloader(request: JsonObject) -> JsonObject:
            return responses[int(request["page"])]

        acquire_snapshot(
            output_root=self.output_root,
            snapshot_date="2025-01-01",
            cooldown_seconds=70,
            downloader=downloader,
            sleep_fn=sleeps.append,
        )

        self.assertEqual(sleeps, [70])

    def test_acquire_rejects_incomplete_page_range(self) -> None:
        with self.assertRaisesRegex(DataError, "without an empty page"):
            acquire_snapshot(
                output_root=self.output_root,
                snapshot_date="2025-01-01",
                max_pages=1,
                cooldown_seconds=0,
                downloader=lambda request: {"1": make_entry(1)},
            )

        self.assertEqual(list(self.output_root.iterdir()), [])

    def test_validation_failure_removes_completed_snapshot(self) -> None:
        responses = [{"1": make_entry(1)}, {}]

        def downloader(request: JsonObject) -> JsonObject:
            return responses[int(request["page"])]

        with patch("scripts.acquire.load_snapshot", side_effect=DataError("invalid")):
            with self.assertRaisesRegex(DataError, "invalid"):
                acquire_snapshot(
                    output_root=self.output_root,
                    snapshot_date="2025-01-01",
                    cooldown_seconds=0,
                    downloader=downloader,
                )

        self.assertEqual(list(self.output_root.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
