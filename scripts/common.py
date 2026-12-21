from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DATA_ROOT = ROOT / "data"
EXPORT_ROOT = ROOT / "exports"
SOURCE_URL = "https://steamspy.com/api.php"
FIELDS = (
    "appid",
    "name",
    "developer",
    "publisher",
    "score_rank",
    "positive",
    "negative",
    "userscore",
    "owners",
    "average_forever",
    "average_2weeks",
    "median_forever",
    "median_2weeks",
    "price",
    "initialprice",
    "discount",
    "ccu",
)
INTEGER_FIELDS = (
    "average_2weeks",
    "average_forever",
    "ccu",
    "median_2weeks",
    "median_forever",
    "negative",
    "positive",
    "userscore",
)
STRING_FIELDS = ("developer", "name", "owners", "publisher")
NULLABLE_STRING_FIELDS = ("discount", "initialprice", "price")

JsonObject = dict[str, Any]


class DataError(ValueError):
    pass


@dataclass(frozen=True)
class Snapshot:
    snapshot_date: str
    directory: Path
    data: JsonObject
    metadata: JsonObject
    page_count: int
    row_count: int
    duplicate_row_count: int

    @property
    def unique_appid_count(self) -> int:
        return len(self.data)


def validate_snapshot_date(value: str) -> None:
    try:
        parsed = date.fromisoformat(value)
    except ValueError as error:
        raise DataError(f"Invalid snapshot date {value!r}; expected YYYY-MM-DD") from error
    if parsed.isoformat() != value:
        raise DataError(f"Invalid snapshot date {value!r}; expected YYYY-MM-DD")


def read_json(path: Path) -> Any:
    try:
        with path.open(encoding="utf8") as handle:
            return json.load(handle)
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise DataError(f"Cannot read JSON from {path}: {error}") from error


def read_json_object(path: Path) -> JsonObject:
    data = read_json(path)
    if not isinstance(data, dict):
        raise DataError(f"Expected a JSON object in {path}")
    return data


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=4)
        handle.write("\n")


def validate_entry(appid: str, entry: Any, context: str) -> None:
    location = f"{context}, App ID {appid!r}"
    if not isinstance(appid, str) or not appid.isdigit() or int(appid) <= 0:
        raise DataError(f"{location}: invalid App ID key")
    if not isinstance(entry, dict):
        raise DataError(f"{location}: expected an object")
    if type(entry.get("appid")) is not int or str(entry["appid"]) != appid:
        raise DataError(f"{location}: appid field does not match its key")

    expected_fields = set(FIELDS)
    actual_fields = set(entry)
    missing = sorted(expected_fields - actual_fields)
    extra = sorted(actual_fields - expected_fields)
    if missing or extra:
        details = []
        if missing:
            details.append(f"missing fields: {', '.join(missing)}")
        if extra:
            details.append(f"unexpected fields: {', '.join(extra)}")
        raise DataError(f"{location}: {'; '.join(details)}")

    for field in INTEGER_FIELDS:
        if type(entry[field]) is not int:
            raise DataError(f"{location}: {field} must be an integer")
    for field in STRING_FIELDS:
        if not isinstance(entry[field], str):
            raise DataError(f"{location}: {field} must be a string")
    for field in NULLABLE_STRING_FIELDS:
        if entry[field] is not None and not isinstance(entry[field], str):
            raise DataError(f"{location}: {field} must be a string or null")
    if type(entry["score_rank"]) not in (int, str):
        raise DataError(f"{location}: score_rank must be an integer or string")


def validate_mapping(data: JsonObject, context: str) -> None:
    for appid, entry in data.items():
        validate_entry(appid, entry, context)


def load_pages(snapshot_dir: Path) -> list[tuple[int, JsonObject]]:
    pages_dir = snapshot_dir / "pages"
    numbered_paths = []
    for path in pages_dir.glob("page_*.json"):
        match = re.fullmatch(r"page_(0|[1-9][0-9]*)\.json", path.name)
        if match is None:
            raise DataError(f"Invalid page filename: {path}")
        numbered_paths.append((int(match.group(1)), path))
    if not numbered_paths:
        raise DataError(f"No pages found in {pages_dir}")

    numbered_paths.sort(key=lambda item: item[0])
    page_numbers = [number for number, _ in numbered_paths]
    if page_numbers != list(range(len(page_numbers))):
        raise DataError(f"Pages in {pages_dir} must be contiguous and start at page_0.json")

    pages = []
    for page_number, path in numbered_paths:
        page = read_json_object(path)
        validate_mapping(page, str(path))
        pages.append((page_number, page))
    return pages


def merge_pages(
    pages: list[tuple[int, JsonObject]],
) -> tuple[JsonObject, int, int]:
    aggregate: JsonObject = {}
    row_count = 0
    duplicate_row_count = 0
    for page_number, page in pages:
        for appid, entry in page.items():
            row_count += 1
            if appid in aggregate:
                duplicate_row_count += 1
                if aggregate[appid] != entry:
                    raise DataError(
                        f"Conflicting duplicate App ID {appid} on page {page_number}"
                    )
            aggregate[appid] = entry
    return aggregate, row_count, duplicate_row_count


def build_metadata(
    snapshot_date: str,
    page_count: int,
    row_count: int,
    unique_appid_count: int,
    duplicate_row_count: int,
) -> JsonObject:
    return {
        "snapshot_date": snapshot_date,
        "source": SOURCE_URL,
        "page_count": page_count,
        "row_count": row_count,
        "unique_appid_count": unique_appid_count,
        "duplicate_row_count": duplicate_row_count,
    }


def discover_snapshots(data_root: Path = DATA_ROOT) -> list[Path]:
    snapshots = []
    for path in data_root.iterdir():
        if path.is_dir() and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", path.name):
            validate_snapshot_date(path.name)
            snapshots.append(path)
    if not snapshots:
        raise DataError(f"No dated snapshots found in {data_root}")
    return sorted(snapshots, key=lambda path: path.name)


def load_snapshot(snapshot_dir: Path) -> Snapshot:
    snapshot_date = snapshot_dir.name
    validate_snapshot_date(snapshot_date)
    pages = load_pages(snapshot_dir)
    aggregate, row_count, duplicate_row_count = merge_pages(pages)
    if not aggregate:
        raise DataError(f"Snapshot {snapshot_date} contains no entries")

    aggregate_path = snapshot_dir / "steamspy.json"
    stored_aggregate = read_json_object(aggregate_path)
    validate_mapping(stored_aggregate, str(aggregate_path))
    if stored_aggregate != aggregate:
        raise DataError(
            f"Aggregate {aggregate_path} does not match its paginated source data"
        )

    metadata_path = snapshot_dir / "metadata.json"
    metadata = read_json_object(metadata_path)
    expected_metadata = build_metadata(
        snapshot_date,
        len(pages),
        row_count,
        len(aggregate),
        duplicate_row_count,
    )
    for key, expected_value in expected_metadata.items():
        if metadata.get(key) != expected_value:
            raise DataError(
                f"Metadata {metadata_path} has incorrect {key}: "
                f"expected {expected_value!r}, found {metadata.get(key)!r}"
            )

    return Snapshot(
        snapshot_date=snapshot_date,
        directory=snapshot_dir,
        data=aggregate,
        metadata=metadata,
        page_count=len(pages),
        row_count=row_count,
        duplicate_row_count=duplicate_row_count,
    )
