from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .common import DATA_ROOT, DataError, Snapshot, discover_snapshots, load_snapshot


def validate_snapshots(data_root: Path = DATA_ROOT) -> list[Snapshot]:
    return [load_snapshot(path) for path in discover_snapshots(data_root)]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate dated SteamSpy snapshots")
    parser.add_argument("--data-root", type=Path, default=DATA_ROOT)
    args = parser.parse_args(argv)
    try:
        snapshots = validate_snapshots(args.data_root)
    except (DataError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    for snapshot in snapshots:
        print(
            f"{snapshot.snapshot_date}: {snapshot.unique_appid_count} unique App IDs, "
            f"{snapshot.page_count} pages, {snapshot.row_count} rows, "
            f"{snapshot.duplicate_row_count} identical duplicate rows"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
