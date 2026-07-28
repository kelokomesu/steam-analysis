# Steam Data Analysis

Cleaning and analysis of the UCSD Steam dataset (~7.8M reviews, ~32k games) using
**DuckDB** and SQL, with Parquet as the storage format and Tableau for final
visualisation.

## Data source

Julian McAuley's group (UCSD) — Steam store, review, and user data scraped in 2017–2018.
Dataset page: https://cseweb.ucsd.edu/~jmcauley/datasets.html#steam_data

Five gzipped files live in `raw_data/` (not committed — 1.4 GB):

| File | Compressed | Rows | Grain |
|---|---:|---:|---|
| `steam_games.json.gz` | 2.7 MB | 32,135 | one game |
| `bundle_data.json.gz` | 92 KB | 615 | one bundle (nested list of games) |
| `australian_user_reviews.json.gz` | 7 MB | 25,799 | one user (nested list of reviews) |
| `australian_users_items.json.gz` | 74 MB | 88,310 | one user (nested list of owned games + playtime) |
| `steam_reviews.json.gz` | 1.3 GB | 7,793,069 | one review |

### The format gotcha

Despite the `.json.gz` extension, these files are **not JSON**. They are Python 2
dictionary literals, one per line:

```
{u'publisher': u'Kotoshiro', u'early_access': False, u'price': 4.99, ...}
```

Single quotes, `True`/`False`, and `u''` prefixes — no JSON parser will read this.
The pipeline's first stage exists solely to fix it.

## Pipeline

```
raw_data/*.json.gz  →  staging/*.jsonl.gz  →  parquet/*.parquet  →  steam.duckdb
   Python literals       real JSON            typed + columnar      analysis
```

`pipeline/01_convert_raw_to_parquet.py` does the first two hops:

1. **Parse** — stream each `.gz` line by line, convert with `ast.literal_eval`
   (not `eval` — it only accepts literals, so a malformed line can't execute code),
   re-emit as real JSON. Streaming keeps memory flat regardless of file size.
2. **Convert** — DuckDB's `read_json_auto(..., sample_size = -1)` infers a schema
   and writes Parquet. `sample_size = -1` scans the whole file before deciding;
   the default 20k-row sample misses columns that only appear late in these files
   (`sentiment` and `metascore` in games, `found_funny`/`compensation`/`user_id`
   in reviews).

Run it (~20 min, dominated by the 1.3 GB reviews file):

```bash
source .venv/bin/activate
python pipeline/01_convert_raw_to_parquet.py
```

All 7,940,928 rows converted with 0 parse failures.

## Setup

```bash
uv venv
source .venv/bin/activate
uv pip install -r requirements.txt
```

## Layout

| Path | Contents |
|---|---|
| `pipeline/` | Python scripts: raw → Parquet |
| `notebooks/` | Exploration and analysis (`02_explore.ipynb`) |
| `sql/` | Saved cleaning and analysis queries |
| `tableau/` | Exports for dashboards |
| `raw_data/`, `staging/`, `parquet/`, `steam.duckdb` | Data — gitignored, reproducible |

## Schema notes (post-conversion)

Things the conversion faithfully carried through that still need cleaning:

- **Nesting.** `bundle_data.items`, `australian_user_reviews.reviews`, and
  `australian_users_items.items` are `STRUCT(...)[]` — a list of records inside a
  single row. These need `UNNEST` into flat tables before they're useful in SQL.
- **Mixed-type columns.** `steam_games.price` and `.metascore` came through as
  `JSON` because they hold both numbers and strings (`"Free to Play"`, `"NA"`).
- **Text that should be typed.** All bundle prices are `VARCHAR` with a `$` prefix
  (`"$66.46"`); nested review dates are prose (`"Posted November 5, 2011."`);
  `helpful` reads `"No ratings yet"`.
- **Already clean.** `steam_reviews.date` inferred as `DATE`, `hours` as `DOUBLE`,
  `early_access` as `BOOLEAN`.

## Analysis

_In progress — findings and dashboard links to follow._
