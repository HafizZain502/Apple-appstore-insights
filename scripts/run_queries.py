"""Run every named block in sql/sqlite/*.sql against a SQLite database and
write each SELECT result to results/<name>.csv.

Usage: python scripts/run_queries.py [--db build/appstore.sqlite] [--rebuild]
"""
import argparse
import csv
import re
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SQL_DIR = ROOT / "sql" / "sqlite"


def parse_blocks(text):
    """Return [(name, sql)] from '-- name: x' headed blocks."""
    parts = re.split(r"^--\s*name:\s*(\S+)\s*$", text, flags=re.M)
    return [(parts[i], parts[i + 1].strip()) for i in range(1, len(parts), 2)]


def run_all(con, out_dir=None):
    results = {}
    for sql_file in sorted(SQL_DIR.glob("*.sql")):
        for name, sql in parse_blocks(sql_file.read_text(encoding="utf-8")):
            statements = [s for s in sql.split(";") if s.strip() and not
                          all(l.strip().startswith("--") or not l.strip() for l in s.splitlines())]
            cur = None
            for stmt in statements:
                cur = con.execute(stmt)
            if cur is not None and cur.description:
                cols = [d[0] for d in cur.description]
                rows = cur.fetchall()
                results[name] = (cols, rows)
                if out_dir is not None:
                    out_dir.mkdir(parents=True, exist_ok=True)
                    with open(out_dir / f"{name}.csv", "w", newline="", encoding="utf-8") as fh:
                        w = csv.writer(fh, lineterminator="\n")
                        w.writerow(cols)
                        w.writerows(rows)
    con.commit()
    return results


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    from build_db import build

    p = argparse.ArgumentParser()
    p.add_argument("--db", default=str(ROOT / "build" / "appstore.sqlite"))
    args = p.parse_args()
    con = build(args.db)
    res = run_all(con, ROOT / "results")
    for name, (cols, rows) in res.items():
        print(f"\n## {name} ({len(rows)} rows)")
        print(" | ".join(cols))
        for r in rows[:12]:
            print(" | ".join("" if v is None else str(v) for v in r))
