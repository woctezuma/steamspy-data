# SteamSpy: Data

Dated snapshots downloaded from [SteamSpy](https://steamspy.com/). The latest snapshot is from January 1, 2025.

## Snapshots

| Snapshot | Pages | Raw rows | Unique App IDs | Identical duplicate rows |
| --- | ---: | ---: | ---: | ---: |
| `2023-02-04` | 61 | 60,567 | 56,911 | 3,656 |
| `2025-01-01` | 80 | 79,811 | 75,814 | 3,997 |

Each `data/YYYY-MM-DD/` directory contains:

- `pages/page_<n>.json`: raw pages of up to 1,000 games, numbered contiguously from zero.
- `steamspy.json`: the aggregate object formed from those pages.
- `metadata.json`: the source URL and verified page, row, App ID, and duplicate counts.

Deterministic CSV exports are available at `exports/YYYY-MM-DD/steamspy.csv`. Their columns follow the schema below, and their rows are sorted by numeric App ID.

## Data schema

`steamspy.json` is a JSON object mapping each Steam `appid` (as a string) to an entry with the following fields:

| Field | Type | Description |
| --- | --- | --- |
| `appid` | integer | Steam application ID |
| `name` | string | Game title |
| `developer` | string | Developer name |
| `publisher` | string | Publisher name |
| `score_rank` | integer or string | Rank based on user score (often empty) |
| `positive` | integer | Number of positive reviews |
| `negative` | integer | Number of negative reviews |
| `userscore` | integer | User score from 0 to 100 (0 when unavailable) |
| `owners` | string | Estimated number of owners as a range, e.g. `"1,000 .. 5,000"` |
| `average_forever` | integer | Average playtime in minutes, all time |
| `average_2weeks` | integer | Average playtime in minutes, last 2 weeks |
| `median_forever` | integer | Median playtime in minutes, all time |
| `median_2weeks` | integer | Median playtime in minutes, last 2 weeks |
| `price` | string or null | Current price in US cents (`"0"` for free games) |
| `initialprice` | string or null | Original price in US cents before discount |
| `discount` | string or null | Current discount percentage |
| `ccu` | integer | Peak concurrent players in the last 24 hours |

## Querying the data

```python
import json

with open("data/2025-01-01/steamspy.json", encoding="utf8") as f:
    data = json.load(f)

top_ccu = sorted(data.values(), key=lambda game: game["ccu"], reverse=True)[:5]
for game in top_ccu:
    print(f"{game['name']}: {game['ccu']:,} players")

most_reviewed = max(
    data.values(), key=lambda game: game["positive"] + game["negative"]
)
print(f"Most reviewed: {most_reviewed['name']}")
```

## Duplicate policy

An App ID can occur on multiple pages when the catalog changes during a download. Pages are processed in numeric order. Identical duplicate entries are collapsed and counted in `metadata.json`; conflicting duplicates are rejected rather than silently overwritten. Validation also checks that every aggregate exactly matches its paginated source data.

All duplicate rows in the current snapshots are identical.

## Validation and CSV exports

Validation and exports use only the Python standard library:

```bash
python -m unittest discover -s tests -v
python -m scripts.validate
python -m scripts.export_csv --check
```

Regenerate every CSV export, or just one snapshot:

```bash
python -m scripts.export_csv
python -m scripts.export_csv --snapshot 2025-01-01
```

## Data acquisition

New downloads require Python 3.10+ and the pinned dependency in `requirements.txt`:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m scripts.acquire
python -m scripts.export_csv
python -m scripts.validate
```

By default, acquisition uses the current UTC date, requests up to 1,000 pages, waits 70 seconds between requests, and stops at the first empty page. It refuses to overwrite an existing snapshot and removes partial output after a failure. Use `--date YYYY-MM-DD`, `--max-pages`, and `--cooldown-seconds` to override those defaults. Acquisition makes real SteamSpy requests and can take hours.

New snapshots record their UTC download timestamp, `steamspypi` version, and cooldown in `metadata.json`. The two existing snapshots predate those acquisition fields, so their metadata contains the verified source and count fields only.

## License

See [LICENSE](LICENSE).
