"""Inspect and (optionally) reset the Frostline demo SQLite DB.

Usage:
    python scripts/demo_db.py count
    python scripts/demo_db.py reset

Uses only stdlib sqlite3. Operates on backend/frostline_local.db by default.
"""

import shutil
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "frostline_local.db"


def _connect(path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def count(path: Path) -> None:
    """Print every table name and its row count (discover tables from sqlite_master)."""
    conn = _connect(path)
    try:
        tables = [
            r[0]
            for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
            ).fetchall()
        ]
        for name in tables:
            n = conn.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
            print(f"{name}: {n}")
    finally:
        conn.close()


def reset(path: Path) -> None:
    """Copy DB to frostline_local.db.<timestamp>.bak, delete all rows from every user table, VACUUM."""
    if not path.exists():
        print(f"No such DB: {path}", file=sys.stderr)
        sys.exit(1)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup = path.with_suffix(f".{timestamp}.bak")
    shutil.copy2(path, backup)
    print(f"Backed up to: {backup}")

    conn = _connect(path)
    try:
        tables = [
            r[0]
            for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
            ).fetchall()
        ]
        for name in tables:
            conn.execute(f'DELETE FROM "{name}"')
            print(f"Deleted all rows from {name}")
        conn.execute("VACUUM")
        conn.commit()
        print("VACUUM complete")
    finally:
        conn.close()


def main() -> None:
    if len(sys.argv) != 2 or sys.argv[1] not in ("count", "reset"):
        print('Usage: python scripts/demo_db.py [count|reset]', file=sys.stderr)
        sys.exit(2)

    command = sys.argv[1]
    if command == "count":
        count(DB_PATH)
    else:
        reset(DB_PATH)


if __name__ == "__main__":
    main()
