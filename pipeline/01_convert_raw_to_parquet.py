import ast
import gzip
import json
from pathlib import Path

import duckdb

# store the filepath so this script always works if you rename or move the project
PROJECT_PATH = Path(__file__).resolve().parent.parent
# data location paths
RAW = PROJECT_PATH / "raw_data"
STAGING = PROJECT_PATH / "staging"
PARQUET = PROJECT_PATH / "parquet"
STAGING.mkdir(exist_ok=True)
PARQUET.mkdir(exist_ok=True)


# convert files to JSON

def to_real_json(name: str) -> None:
    '''
    Takes in a filename and builds both the literal eval and the to JSON paths.
    '''
    raw_path = RAW / f"{name}.json.gz"
    staged_path = STAGING / f"{name}.jsonl.gz"
    rows_converted, rows_skipped = 0, 0
    
    with gzip.open(raw_path, "rt", encoding="utf-8") as raw_file, \
         gzip.open(staged_path, "wt", encoding="utf-8") as json_file: # open both files at once
        for line in raw_file: # for each line in the raw data
            try:
                record = ast.literal_eval(line.strip()) # try to  eval the string
                json_file.write(json.dumps(record, ensure_ascii=False) + "\n") # turns the string into JSON format
                rows_converted += 1
            except (ValueError, SyntaxError):
                rows_skipped += 1
            if (rows_converted + rows_skipped) % 500_000 == 0: # progress tracker for larger files
                print(f" ...{rows_converted + rows_skipped} lines")
                print(f"{rows_skipped} bad lines!")

    print(f"{name}: {rows_converted} rows converted, {rows_skipped} bad lines skipped")



def to_parquet(name: str) -> None:
    raw_path = STAGING / f"{name}.jsonl.gz"
    staged_path = PARQUET / f"{name}.parquet"
    # run a sql statement where data flows from one file to another with no database connected
    duckdb.sql(f"""
        COPY (
               SELECT * FROM read_json_auto('{raw_path}', sample_size = -1)
        ) TO '{staged_path}' (FORMAT parquet)
    """)
    print(f"{name}: wrote {staged_path.name}")



FILES = [
    "bundle_data",
    "steam_games",
    "australian_user_reviews",
    "australian_users_items",
    "steam_reviews"            
]

if __name__ == "__main__":
    for name in FILES:
        print(f"=== {name} ===")
        to_real_json(name)
        to_parquet(name)

