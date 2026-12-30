"""Observe disposable SQLite backups, not arbitrary or production databases."""
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
import sqlite3

from triage import SIGNALS, ingest


@dataclass(frozen=True)
class Observation:
    job: str
    seq: int
    exit_code: int | None


def restorable(path, job, seq):
    if not path.is_file() or path.is_symlink() or path.stat().st_size > 65536:
        return False
    try:
        with closing(sqlite3.connect(path.resolve().as_uri()+"?mode=ro", uri=True)) as source:
            source.execute("PRAGMA trusted_schema=OFF")
            if source.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                return False
            with closing(sqlite3.connect(":memory:")) as restored:
                source.backup(restored)
                restored.execute("PRAGMA trusted_schema=OFF")
                if restored.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                    return False
                tables = restored.execute("SELECT type,name FROM sqlite_schema").fetchall()
                if tables != [("table","receipt")]:
                    return False
                rows = restored.execute("SELECT job,generation,payload FROM receipt LIMIT 2").fetchall()
                return rows == [(job, seq, f"{job}/{seq}/complete")]
    except sqlite3.DatabaseError:
        return False


def feed(db, step, arrival, observation, artifact=None):
    """Supply only observed status to the same policy; keep streaks across reopens."""
    job, seq, rc = observation.job, observation.seq, observation.exit_code
    if rc is None:
        signal = "finished"
    elif rc == 0 and (artifact is None or restorable(artifact, job, seq)):
        signal = "verified"
    else:
        # Only earlier generations of this job contribute, never later replays.
        # This laboratory runner uses a single writer per database.
        rows = db.execute("""SELECT signal FROM history WHERE job=? AND seq<?
                             AND signal<>? ORDER BY seq DESC LIMIT 2""",
                          (job, seq, SIGNALS.index("finished"))).fetchall()
        urgent = len(rows) == 2 and all(SIGNALS[r[0]] in ("failed", "critical") for r in rows)
        signal = "critical" if urgent else "failed"
    result = ingest(db, [(arrival,job,seq,SIGNALS.index(signal))], step)
    notices = result["new_proposals"]
    if not notices:
        return None
    if len(notices) != 1 or notices[0][:2] != [job,seq]:
        raise ValueError("wrong notice identity")
    return notices[0][2]
