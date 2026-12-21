from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
import time
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Callable

from .common import (
    DATA_ROOT,
    DataError,
    JsonObject,
    Snapshot,
    build_metadata,
    load_snapshot,
    merge_pages,
    validate_mapping,
    validate_snapshot_date,
    write_json,
)

try:
    from steamspypi import download as steamspy_download
except ImportError:
    steamspy_download = None


def steamspypi_version() -> str:
    try:
        return version("steamspypi")
    except PackageNotFoundError:
        return "unknown"


def acquire_snapshot(
    output_root: Path = DATA_ROOT,
    snapshot_date: str | None = None,
    max_pages: int = 1000,
    cooldown_seconds: int = 70,
    downloader: Callable[[JsonObject], JsonObject] | None = None,
    sleep_fn: Callable[[int], None] = time.sleep,
    downloaded_at: str | None = None,
) -> Snapshot:
    snapshot_date = snapshot_date or datetime.now(timezone.utc).date().isoformat()
    validate_snapshot_date(snapshot_date)
    if max_pages < 1:
        raise DataError("max_pages must be at least 1")
    if cooldown_seconds < 0:
        raise DataError("cooldown_seconds cannot be negative")

    output_root.mkdir(parents=True, exist_ok=True)
    snapshot_dir = output_root / snapshot_date
    if snapshot_dir.exists():
        raise DataError(f"Snapshot already exists: {snapshot_dir}")

    if downloader is None:
        if steamspy_download is None:
            raise DataError(
                "steamspypi is required for acquisition; "
                "run python -m pip install -r requirements.txt"
            )
        downloader = steamspy_download

    downloaded_at = downloaded_at or datetime.now(timezone.utc).isoformat(
        timespec="seconds"
    )
    temp_dir = Path(tempfile.mkdtemp(prefix=f".{snapshot_date}-", dir=output_root))
    renamed = False
    try:
        pages_dir = temp_dir / "pages"
        pages_dir.mkdir()
        pages = []
        completed = False
        for page_number in range(max_pages):
            if page_number and cooldown_seconds:
                sleep_fn(cooldown_seconds)
            page = downloader({"request": "all", "page": str(page_number)})
            if not isinstance(page, dict):
                raise DataError(f"SteamSpy page {page_number} is not a JSON object")
            if not page:
                completed = True
                break
            validate_mapping(page, f"SteamSpy page {page_number}")
            pages.append((page_number, page))
            write_json(pages_dir / f"page_{page_number}.json", page)

        if not completed:
            raise DataError(
                f"Reached max_pages={max_pages} without an empty page; "
                "increase --max-pages to ensure the snapshot is complete"
            )
        if not pages:
            raise DataError("SteamSpy returned no data")

        aggregate, row_count, duplicate_row_count = merge_pages(pages)
        write_json(temp_dir / "steamspy.json", aggregate)
        metadata = build_metadata(
            snapshot_date,
            len(pages),
            row_count,
            len(aggregate),
            duplicate_row_count,
        )
        metadata.update(
            {
                "downloaded_at": downloaded_at,
                "steamspypi_version": steamspypi_version(),
                "cooldown_seconds": cooldown_seconds,
            }
        )
        write_json(temp_dir / "metadata.json", metadata)
        temp_dir.rename(snapshot_dir)
        renamed = True
        return load_snapshot(snapshot_dir)
    except Exception:
        shutil.rmtree(temp_dir, ignore_errors=True)
        if renamed:
            shutil.rmtree(snapshot_dir, ignore_errors=True)
        raise


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Download a complete, dated SteamSpy snapshot"
    )
    parser.add_argument("--data-root", type=Path, default=DATA_ROOT)
    parser.add_argument("--date", help="Snapshot date in YYYY-MM-DD form; defaults to today UTC")
    parser.add_argument("--max-pages", type=int, default=1000)
    parser.add_argument("--cooldown-seconds", type=int, default=70)
    args = parser.parse_args(argv)
    try:
        snapshot = acquire_snapshot(
            output_root=args.data_root,
            snapshot_date=args.date,
            max_pages=args.max_pages,
            cooldown_seconds=args.cooldown_seconds,
        )
    except (DataError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    print(
        f"Created {snapshot.directory} with {snapshot.unique_appid_count} "
        f"unique App IDs from {snapshot.page_count} pages"
    )
    print(f"Run python -m scripts.export_csv --snapshot {snapshot.snapshot_date}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
