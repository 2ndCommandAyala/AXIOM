"""Offline demo: use a disposable database and only synthetic input fields."""
import csv
import tempfile
from contextlib import closing
from pathlib import Path
from triage import HERE, HEADER, open_db, read_events, load_policy, ingest, status


def main():
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "example.csv"
        db = Path(d) / "example.db"
        with (HERE / "events.csv").open(newline="") as src, path.open("w", newline="") as out:
            w = csv.writer(out)
            w.writerow(HEADER)
            for row in csv.DictReader(src):
                w.writerow([row[k] for k in HEADER])
        step = load_policy()
        events = read_events(path)
        with closing(open_db(db, create=True)) as connection:
            proposals = ingest(connection, events, step)["new_proposals"]
        print(f"Offline only: {len(events)} observations, {len(proposals)} proposed notices")
        for job, seq, action in proposals:
            print(f"  Job {job} at sequence {seq}: {action}")
        with closing(open_db(db)) as connection:
            replay = ingest(connection, events, step)
            state = status(connection)
        print(f"After reopening and replaying: {len(replay['new_proposals'])} new proposals")
        for job, (seq, level) in state["jobs"].items():
            print(f"  Job {job}: {level} (last sequence {seq})")
        print("No notifications sent.")


if __name__ == "__main__":
    main()
