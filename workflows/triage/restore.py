"""Read-only review and exclusive paused staging of offline laboratory pairs."""
from contextlib import closing
from ctypes import CDLL, c_char_p, c_uint, c_uint32
from dataclasses import dataclass
import os
from pathlib import Path
import sqlite3
import stat

import sender

MATCH = CDLL(str(Path(__file__).resolve().parents[2]/'build/restore.so')).restore_match
MATCH.argtypes = [c_char_p,c_uint,c_uint32,c_char_p,c_uint,c_char_p,c_uint,c_char_p,c_uint]
MATCH.restype = c_uint


class Mismatch(ValueError):
    pass


def check(valid):
    if not valid:
        raise Mismatch('incomplete or conflicting backup pair')


def read_regular(path):
    info = path.lstat()
    check(stat.S_ISREG(info.st_mode) and 0<info.st_size<=1048576)
    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:
        current = os.fstat(f.fileno())
        check(os.path.samestat(info,current) and stat.S_ISREG(current.st_mode))
        data = f.read(1048577)
        check(len(data)==info.st_size and os.fstat(f.fileno()).st_mtime_ns==info.st_mtime_ns)
        return data


def queue(data):
    # Only a closed single-file DELETE-journal SQLite backup is supported.
    # Deserialize a private copy; never open the source with SQLite.
    check(data[:16]==b'SQLite format 3\0' and data[18:20]==b'\1\1')
    page = int.from_bytes(data[16:18],'big')
    check((65536 if page==1 else page)*int.from_bytes(data[28:32],'big')==len(data))
    with closing(sqlite3.connect(':memory:')) as db:
        db.deserialize(data)
        db.execute('PRAGMA trusted_schema=OFF')
        db.execute('PRAGMA query_only=ON')
        check(db.execute('PRAGMA application_id').fetchone()==(sender.APP,))
        check(db.execute('PRAGMA user_version').fetchone()==(1,))
        check(db.execute('PRAGMA integrity_check').fetchall()==[('ok',)])
        check(dict(db.execute('SELECT name,sql FROM sqlite_schema'))==
              {'control':sender.CONTROL,'batch':sender.BATCH})
        return sender.snapshot(db)


@dataclass(frozen=True)
class Review:
    stream: int
    resolved: int
    committed: int
    generation: int
    was_paused: bool

    @property
    def receipt_required(self):
        return self.committed!=self.resolved


def inspect_pair(database,media):
    try:
        key,batches = queue(database)
        rows = b''.join(b[1] for b in batches)
        codes = b''.join(b[2] or b'' for b in batches)
        ends = bytes(start+len(data)//3 for start,data,_ in batches)
        gen = MATCH(media,len(media),key,rows,len(rows)//3,codes,len(codes),ends,len(ends))
        check(0<gen<=len(ends))
        return Review(key,len(codes),ends[gen-1],gen,media[2560:3584]==bytes(1024))
    except (sqlite3.Error,ValueError,OverflowError) as e:
        raise Mismatch('cannot qualify backup pair') from e


def load_pair(source,disk):
    # Quiescent local snapshots from a trusted owner, never live databases.
    source,disk = Path(source),Path(disk)
    check(not any(os.path.lexists(str(source)+suffix) for suffix in ('-journal','-wal','-shm')))
    db,media = read_regular(source),read_regular(disk)
    return inspect_pair(db,media),db,media


def compare(source,disk):
    return load_pair(source,disk)[0]


def stage(source,disk,destination):
    # Use the exact snapshot bytes examined, not a later reopen. A partial
    # staging attempt is never a release: discard it and use a new directory.
    _,db,media = load_pair(source,disk)
    return stage_bytes(db,media,destination)


def stage_bytes(db,media,destination):
    inspect_pair(db,media)
    paused = media[:2560]+bytes(1024)+media[3584:]
    dest = Path(destination)
    dest.mkdir(mode=0o700)
    for name,data in [('sender.sqlite',db),('guest.raw',paused)]:
        with (dest/name).open('xb') as f:
            check(f.write(data)==len(data))
            f.flush()
            os.fsync(f.fileno())
    result,staged_db,staged_disk = load_pair(dest/'sender.sqlite',dest/'guest.raw')
    check(staged_db==db and staged_disk==paused and result.was_paused)
    return result
