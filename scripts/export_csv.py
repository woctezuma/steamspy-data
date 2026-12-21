from __future__ import annotations

import argparse
import csv
import io
import sys
from pathlib import Path

from .common import (
    DATA_ROOT,
    EXPORT_ROOT,
    FIELDS,
    DataError,
    JsonObject,
    Snapshot,
    discover_snapshots,
    load_snapshot,
)


def render_csv(data: JsonObject) -> str:
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(FIELDS)
    for appid in sorted(data, key=int):
        entry = data[appid]
        writer.writerow([entry[field] for field in FIELDS])
    return output.getvalue()


def export_snapshot(
    snapshot: Snapshot,
    export_root: Path = EXPORT_ROOT,
    check: bool = False,
) -> Path:
    output_path = export_root / snapshot.snapshot_date / "steamspy.csv"
    expected = render_csv(snapshot.data)
    if check:
        try:
            with output_path.open(encoding="utf8", newline="") as handle:
                actual = handle.read()
        except OSError as error:
            raise DataError(f"Cannot read CSV export {output_path}: {error}") from error
        if actual != expected:
            raise DataError(
                f"CSV export {output_path} is stale; run python -m scripts.export_csv"
            )
    else:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with output_path.open("w", encoding="utf8", newline="") as handle:
            handle.write(expected)
    return output_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export dated snapshots as CSV")
    parser.add_argument("--data-root", type=Path, default=DATA_ROOT)
    parser.add_argument("--export-root", type=Path, default=EXPORT_ROOT)
    parser.add_argument("--snapshot", help="Export only this YYYY-MM-DD snapshot")
    parser.add_argument(
        "--check",
        action="store_true",
        help="Fail instead of writing when an export is missing or stale",
    )
    args = parser.parse_args(argv)
    try:
        snapshot_dirs = discover_snapshots(args.data_root)
        if args.snapshot:
            snapshot_dirs = [
                path for path in snapshot_dirs if path.name == args.snapshot
            ]
            if not snapshot_dirs:
                raise DataError(f"Snapshot not found: {args.snapshot}")
        snapshots = [load_snapshot(path) for path in snapshot_dirs]
        for snapshot in snapshots:
            output_path = export_snapshot(snapshot, args.export_root, args.check)
            action = "Verified" if args.check else "Wrote"
            print(f"{action} {output_path} ({snapshot.unique_appid_count} rows)")
    except (DataError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
