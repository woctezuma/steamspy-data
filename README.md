# SteamSpy: Data

This folder contains data downloaded from SteamSpy on January 1, 2025.

### Data schema

`steamspy.json` is a JSON object mapping each Steam `appid` (as a string) to an entry with the following fields:

| Field | Description |
| --- | --- |
| `appid` | Steam application ID (integer) |
| `name` | Game title |
| `developer` | Developer name |
| `publisher` | Publisher name |
| `score_rank` | Rank based on user score (often empty) |
| `positive` | Number of positive reviews |
| `negative` | Number of negative reviews |
| `userscore` | User score from 0 to 100 (0 when unavailable) |
| `owners` | Estimated number of owners as a range string, e.g. `"200,000,000 .. 500,000,000"` |
| `average_forever` | Average playtime in minutes, all time |
| `average_2weeks` | Average playtime in minutes, last 2 weeks |
| `median_forever` | Median playtime in minutes, all time |
| `median_2weeks` | Median playtime in minutes, last 2 weeks |
| `price` | Current price in US cents (`"0"` for free games) |
| `initialprice` | Original price in US cents before discount |
| `discount` | Current discount percentage |
| `ccu` | Peak concurrent players in the last 24 hours |

The `data/` folder contains the same entries split into individual pages of 1,000 games each, named `<date>_steamspy_page_<n>.json`.

### Querying the data

```python
import json

with open('steamspy.json', encoding='utf8') as f:
    data = json.load(f)

# Top 5 games by concurrent players
top_ccu = sorted(data.values(), key=lambda g: g['ccu'], reverse=True)[:5]
for game in top_ccu:
    print(f"{game['name']}: {game['ccu']:,} players")

# Most reviewed games
most_reviewed = max(data.values(), key=lambda g: g['positive'] + g['negative'])
print(f"Most reviewed: {most_reviewed['name']}")
```

### Data acquisition

```python
import json
import steamspypi

data = steamspypi.download_all_pages(num_pages=100)

with open('steamspy.json', 'w', encoding='utf8') as f:
    json.dump(data, f)

```

```
Downloading page=0 on Sat Feb  4 13:25:49 2023
Sleeping for 70 seconds on Sat Feb  4 13:25:50 2023
Downloading page=1 on Sat Feb  4 13:27:00 2023
Sleeping for 70 seconds on Sat Feb  4 13:27:00 2023
[...]
Downloading page=61 on Sat Feb  4 14:37:24 2023
Setting the number of pages from 100 (input) to 61 (actual).
```

