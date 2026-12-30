"""Synthetic copy process. Only create a new copy.db in a disposable working directory."""
from contextlib import closing
from pathlib import Path
import sqlite3
import sys


def main(job, seq, action):
    if action == "failed":
        return 17
    if action == "missing":
        return 0
    if action not in {"good", "foreign", "stale", "changed", "schema", "truncated"}:
        return 2
    path = Path("copy.db")
    with path.open("xb"):
        pass
    with closing(sqlite3.connect(":memory:")) as source:
        if action == "schema":
            source.execute("CREATE TABLE old_format(value TEXT)")
        else:
            source.execute("CREATE TABLE receipt(job TEXT, generation INTEGER, payload TEXT)")
            source.execute("INSERT INTO receipt VALUES(?,?,?)",
                           ("other" if action == "foreign" else job,
                            seq - 1 if action == "stale" else seq,
                            "wrong" if action == "changed" else f"{job}/{seq}/complete"))
        source.commit()
        with closing(sqlite3.connect(path)) as dest:
            source.backup(dest)
    if action == "truncated":
        with path.open("r+b") as f:
            f.truncate(256)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], int(sys.argv[2]), sys.argv[3]))
