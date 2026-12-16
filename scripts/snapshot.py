"""Penyimpanan snapshot DW."""
import os
import sqlite3
from pathlib import Path
from tempfile import NamedTemporaryFile


def write_snapshot(path, load):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as temporary:
        staging = Path(temporary.name)
    try:
        db = sqlite3.connect(staging)
        try:
            db.execute("PRAGMA foreign_keys = ON")
            db.executescript(Path(__file__).with_name("schema.sql").read_text())
            with db:
                load(db)
        finally:
            db.close()
        os.replace(staging, path)
    finally:
        staging.unlink(missing_ok=True)
