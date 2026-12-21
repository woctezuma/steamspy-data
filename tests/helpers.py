from __future__ import annotations

from pathlib import Path

from scripts.common import (
    JsonObject,
    build_metadata,
    merge_pages,
    write_json,
)


def make_entry(appid: int, **overrides: object) -> JsonObject:
    entry = {
        "appid": appid,
        "name": f"Game {appid}",
        "developer": "Developer",
        "publisher": "Publisher",
        "score_rank": "",
        "positive": 10,
        "negative": 2,
        "userscore": 80,
        "owners": "1,000 .. 5,000",
        "average_forever": 60,
        "average_2weeks": 30,
        "median_forever": 45,
        "median_2weeks": 20,
        "price": "1000",
        "initialprice": "1000",
        "discount": "0",
        "ccu": 5,
    }
    entry.update(overrides)
    return entry


def write_test_snapshot(
    data_root: Path,
    snapshot_date: str,
    pages: list[tuple[int, JsonObject]],
) -> Path:
    snapshot_dir = data_root / snapshot_date
    for page_number, page in pages:
        write_json(snapshot_dir / "pages" / f"page_{page_number}.json", page)
    aggregate, row_count, duplicate_row_count = merge_pages(pages)
    write_json(snapshot_dir / "steamspy.json", aggregate)
    metadata = build_metadata(
        snapshot_date,
        len(pages),
        row_count,
        len(aggregate),
        duplicate_row_count,
    )
    write_json(snapshot_dir / "metadata.json", metadata)
    return snapshot_dir
