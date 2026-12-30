"""Offline AXIOM triage host. No scheduler, network, or delivery adapter."""
import argparse
import csv
import ctypes as C
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
from contextlib import closing

HERE = Path(__file__).resolve().parent
SIGNALS = ("verified", "failed", "critical", "finished")
ACTIONS = ("quiet", "replay", "hold", "open", "escalate", "recover", "update")
NOTICE = frozenset(ACTIONS[3:])
HEADER = ["arrival", "job", "sequence", "signal"]
SCHEMA = """
CREATE TABLE control(id INTEGER PRIMARY KEY CHECK(id=1),
                     paused INTEGER NOT NULL CHECK(paused IN (0,1))) STRICT;
INSERT INTO control VALUES(1,0);
CREATE TABLE history(
    id INTEGER PRIMARY KEY, job TEXT NOT NULL, seq INTEGER NOT NULL CHECK(seq>=0),
    signal INTEGER NOT NULL CHECK(signal BETWEEN 0 AND 3),
    level INTEGER NOT NULL CHECK(level BETWEEN 0 AND 3),
    action TEXT NOT NULL CHECK(action IN ('quiet','hold','open','escalate','recover','update')),
    UNIQUE(job,seq)
) STRICT;
PRAGMA application_id=1096308789;
PRAGMA user_version=1;
"""


class State(C.Structure):
    _fields_ = [("seq", C.c_int64), ("level", C.c_int32)]


def load_policy():
    fn = C.CDLL(str(HERE.parents[1] / "build/triage.so")).triage_step
    fn.argtypes = [C.POINTER(State), C.c_int64, C.c_int32]
    fn.restype = C.c_int
    return fn


def regular(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("expected a regular local file")


def read_events(path):
    regular(path)
    if path.stat().st_size > 1048576:
        raise ValueError("batch exceeds 1 MiB")
    with path.open(encoding="ascii", newline="") as f:
        rows = csv.reader(f, strict=True)
        if next(rows, None) != HEADER:
            raise ValueError("expected four input fields, without labels")
        events = []
        last = -1
        for row in rows:
            if len(row) != 4 or len(events) >= 4096:
                raise ValueError("invalid record or batch limit")
            arrival, job, seq, name = row
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,31}", job):
                raise ValueError("invalid job")
            for number in (arrival, seq):
                if not re.fullmatch(r"0|[1-9][0-9]{0,18}", number) or int(number) >= 2**63:
                    raise ValueError("invalid sequence")
            if int(arrival) <= last or name not in SIGNALS:
                raise ValueError("out-of-order batch or unknown signal")
            last = int(arrival)
            events.append((last, job, int(seq), SIGNALS.index(name)))
    if not events:
        raise ValueError("empty batch")
    return events


def open_db(path, create=False):
    if create:
        with path.open("xb"):
            pass
    regular(path)
    db = sqlite3.connect(path.resolve().as_uri() + "?mode=rw", uri=True,
                         timeout=5, isolation_level=None)
    try:
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA synchronous=FULL")
        if create:
            db.executescript("BEGIN IMMEDIATE;" + SCHEMA + "COMMIT;")
        if (db.execute("PRAGMA application_id").fetchone() != (1096308789,) or
                db.execute("PRAGMA user_version").fetchone() != (1,) or
                db.execute("SELECT paused FROM control WHERE id=1").fetchone() not in ((0,), (1,))):
            raise ValueError("wrong database or version")
        return db
    except BaseException:
        db.close()
        raise


def ingest(db, events, step):
    # One transaction covers each batch, including all policy state and
    # proposed notices. Nothing is printed until after the commit.
    db.execute("BEGIN IMMEDIATE")
    try:
        if db.execute("SELECT paused FROM control").fetchone() != (0,):
            raise ValueError("paused")
        decisions, notices = [], []
        for arrival, job, seq, signal in events:
            prior = db.execute("SELECT seq,level FROM history WHERE job=? ORDER BY seq DESC LIMIT 1",
                               (job,)).fetchone()
            state = State(*(prior or (-1, 3)))
            key = (job, seq)
            existing = db.execute("SELECT signal FROM history WHERE job=? AND seq=?", key).fetchone()
            if existing and existing != (signal,):
                raise ValueError("conflicting event for a recorded sequence")
            code = step(C.byref(state), seq, signal)
            if not 0 <= code < len(ACTIONS):
                raise ValueError("policy refused input")
            action = ACTIONS[code]
            if action != "replay":
                db.execute("INSERT INTO history(job,seq,signal,level,action) VALUES(?,?,?,?,?)",
                           (job, seq, signal, state.level, action))
            decisions.append([arrival, action])
            if action in NOTICE:
                notices.append([job, seq, action])
        db.commit()
        return {"decisions": decisions, "new_proposals": notices}
    except BaseException:
        db.rollback()
        raise


def status(db):
    db.execute("BEGIN")
    try:
        jobs, proposals = {}, []
        for job, seq, level, action in db.execute("SELECT job,seq,level,action FROM history ORDER BY id"):
            jobs[job] = [seq, SIGNALS[level] if level != 3 else "unknown"]
            if action in NOTICE:
                proposals.append([job, seq, action])
        paused = db.execute("SELECT paused FROM control").fetchone()[0]
        return {"jobs": jobs, "proposals": proposals, "paused": bool(paused)}
    finally:
        db.rollback()


def copy_paused(db, dest):
    # Copy from one consistent read transaction, never over a prior file.
    db.execute("BEGIN")
    try:
        if db.execute("SELECT paused FROM control").fetchone() != (1,):
            raise ValueError("pause before snapshot or restore")
        if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise ValueError("invalid snapshot")
        with dest.open("xb"):
            pass
        with closing(sqlite3.connect(dest)) as target:
            db.backup(target)
            if target.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                raise ValueError("copy failed validation")
    finally:
        db.rollback()
    return {"copied": True, "paused": True}


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("init","ingest","status","pause","resume","snapshot","restore"))
    parser.add_argument("db", type=Path)
    parser.add_argument("file", type=Path, nargs="?")
    a = parser.parse_args()
    if (a.command in ("ingest", "snapshot", "restore")) != (a.file is not None):
        parser.error("ingest, snapshot and restore each require a second file")
    with closing(open_db(a.db, a.command == "init")) as db:
        if a.command == "ingest":
            result = ingest(db, read_events(a.file), load_policy())
        elif a.command in ("snapshot", "restore"):
            result = copy_paused(db, a.file)
        else:
            if a.command in ("pause", "resume"):
                db.execute("UPDATE control SET paused=? WHERE id=1", (a.command=="pause",))
            result = status(db)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, csv.Error, sqlite3.Error) as exc:
        sys.exit("Triage stopped: " + (str(exc) if type(exc) is ValueError else type(exc).__name__))
