"""Load the five CSV files into a local SQLite database.

Import order: AppleStore.csv first (one row per app), then the four
appleStore_description*.csv files, which split one description table into
four parts. The combined description table is built later by SQL.

Usage: python scripts/build_db.py [--db build/appstore.sqlite]
"""
import argparse
import csv
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
csv.field_size_limit(sys.maxsize)

APPS_COLUMNS = [
    ("row_index", "INTEGER"), ("id", "INTEGER"), ("track_name", "TEXT"),
    ("size_bytes", "INTEGER"), ("currency", "TEXT"), ("price", "REAL"),
    ("rating_count_tot", "INTEGER"), ("rating_count_ver", "INTEGER"),
    ("user_rating", "REAL"), ("user_rating_ver", "REAL"), ("ver", "TEXT"),
    ("cont_rating", "TEXT"), ("prime_genre", "TEXT"), ("sup_devices_num", "INTEGER"),
    ("ipadSc_urls_num", "INTEGER"), ("lang_num", "INTEGER"), ("vpp_lic", "INTEGER"),
]
DESC_COLUMNS = [("id", "INTEGER"), ("track_name", "TEXT"), ("size_bytes", "INTEGER"),
                ("app_desc", "TEXT")]


def load_csv(con, table, path, columns):
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.reader(fh)
        header = next(reader)
        if len(header) != len(columns):
            raise ValueError(f"{path.name}: expected {len(columns)} columns, got {len(header)}")
        con.execute(f'DROP TABLE IF EXISTS "{table}"')
        con.execute(f'CREATE TABLE "{table}" ({", ".join(f"{c} {t}" for c, t in columns)})')
        marks = ",".join("?" * len(columns))
        con.executemany(f'INSERT INTO "{table}" VALUES ({marks})', reader)


def build(db_path, data_dir=ROOT):
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    data_dir = Path(data_dir)
    con = sqlite3.connect(db_path)
    load_csv(con, "AppleStore", data_dir / "AppleStore.csv", APPS_COLUMNS)
    for i in range(1, 5):
        load_csv(con, f"appleStore_description{i}", data_dir / f"appleStore_description{i}.csv",
                 DESC_COLUMNS)
    con.commit()
    return con


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--db", default=str(ROOT / "build" / "appstore.sqlite"))
    args = p.parse_args()
    con = build(args.db)
    n = con.execute("SELECT COUNT(*) FROM AppleStore").fetchone()[0]
    print(f"Loaded {n} apps into {args.db}")
