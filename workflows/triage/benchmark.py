"""Synthetic, offline reference only. No connection to a live scheduler."""
import csv
import sqlite3
from pathlib import Path

HERE = Path(__file__).resolve().parent


def check():
    with (HERE / "events.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    sql = (HERE / "reference.sql").read_text()
    db = sqlite3.connect(":memory:")
    db.execute("""CREATE TABLE events(
        arrival INTEGER PRIMARY KEY, job TEXT NOT NULL, seq INTEGER NOT NULL CHECK(seq>=0),
        signal TEXT NOT NULL CHECK(signal IN ('verified','finished','failed','critical'))
    ) STRICT""")
    expected = []
    for row in rows:
        db.execute("INSERT INTO events VALUES(?,?,?,?)",
                   (int(row["arrival"]), row["job"], int(row["sequence"]), row["signal"]))
        expected.append((int(row["arrival"]), row["expected"]))
        # Check every prefix: later observations must not rewrite earlier decisions.
        if db.execute(sql).fetchall() != expected:
            raise ValueError(f"reference discrepancy at {row['arrival']}")
    db.close()
    notices = [(n, action) for n, action in expected
               if action not in ("hold", "quiet", "replay")]
    print(f"{len(expected)} decisions matched; {len(notices)} proposed notices; no delivery")
    print(" ".join(f"{n}:{action}" for n, action in notices))


if __name__ == "__main__":
    check()
