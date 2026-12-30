"""Single-stream, bounded host queue for a trusted one-boot local bridge."""
from contextlib import closing, contextmanager
from hashlib import sha256
import os
from pathlib import Path
import sqlite3
from struct import pack
import sys

APP = 0x41583335
CONTROL = """CREATE TABLE control(
    id INTEGER PRIMARY KEY CHECK(id=1),
    stream INTEGER NOT NULL CHECK(stream BETWEEN 1 AND 4294967295),
    queued INTEGER NOT NULL CHECK(queued BETWEEN 0 AND 200),
    resolved INTEGER NOT NULL CHECK(resolved BETWEEN 0 AND queued)
) STRICT"""
BATCH = """CREATE TABLE batch(
    base INTEGER PRIMARY KEY CHECK(base BETWEEN 0 AND 199),
    data BLOB NOT NULL CHECK(length(data) BETWEEN 3 AND 600 AND length(data)%3=0),
    actions BLOB CHECK(actions IS NULL OR length(actions)*3=length(data)),
    digest BLOB NOT NULL CHECK(length(digest)=32)
) STRICT"""


def require(ok):
    if not ok:
        raise ValueError('invalid sender state or response')


def frame(stream, base, data):
    head = pack('<4sHIH',b'AX31',len(data)//3,stream,base)
    body = head+data
    return body+bytes([sum(body)%256,10])


def digest(stream,base,data,actions=None):
    # Accidental damage detection, not authentication or anti-rollback.
    return sha256(frame(stream,base,data)+(actions or b'')).digest()


@contextmanager
def transaction(path, create=False):
    path = Path(path)
    if create:
        os.close(os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600))
    require(not path.is_symlink() and path.is_file())
    with closing(sqlite3.connect(path.resolve().as_uri()+'?mode=rw',uri=True,
                                 timeout=0,isolation_level=None)) as db:
        db.execute('PRAGMA trusted_schema=OFF')
        db.execute('PRAGMA synchronous=FULL')
        require(db.execute('PRAGMA journal_mode').fetchone()==('delete',))
        db.execute('BEGIN IMMEDIATE')
        try:
            if not create:
                require(db.execute('PRAGMA application_id').fetchone()==(APP,))
                require(db.execute('PRAGMA user_version').fetchone()==(1,))
                require(db.execute('PRAGMA integrity_check').fetchall()==[('ok',)])
                require(dict(db.execute('SELECT name,sql FROM sqlite_schema'))==
                        {'control':CONTROL,'batch':BATCH})
            yield db
            db.execute('COMMIT')
        except BaseException:
            if db.in_transaction:
                db.execute('ROLLBACK')
            raise


def initialize(path, stream):
    require(type(stream) is int and 1<=stream<=0xffffffff)
    with transaction(path,True) as db:
        db.execute(f'PRAGMA application_id={APP}')
        db.execute('PRAGMA user_version=1')
        db.execute(CONTROL)
        db.execute(BATCH)
        db.execute('INSERT INTO control VALUES(1,?,0,0)',(stream,))


def snapshot(db):
    (stream,queued,resolved), = db.execute('SELECT stream,queued,resolved FROM control')
    rows = []
    total = done = 0
    history = [{} for _ in range(8)]
    for base,data,actions,checksum in db.execute('SELECT * FROM batch ORDER BY base'):
        require(base==total and total+len(data)//3<=200)
        require(checksum==digest(stream,base,data,actions))
        for i in range(0,len(data),3):
            job,seq,obs = data[i:i+3]
            require(job<8 and 1<=seq<=32 and obs<=3)
            prior = history[job]
            require((seq in prior and prior[seq]==obs) or seq==len(prior)+1)
            prior[seq] = obs
        total += len(data)//3
        if actions is not None:
            require(base==done and set(actions)<=set(b'012345'))
            done += len(actions)
        rows.append((base,data,actions))
    require((queued,resolved)==(total,done))
    return stream,rows


def enqueue(path,stream,base,data):
    require(type(stream) is int and type(base) is int and type(data) is bytes)
    require(0<=base<200 and 3<=len(data)<=600 and len(data)%3==0)
    with transaction(path) as db:
        actual,rows = snapshot(db)
        require(stream==actual)
        for offset,prior,_ in rows:
            if offset==base:
                require(prior==data)
                return False
        require(base==sum(len(r[1])//3 for r in rows) and base+len(data)//3<=200)
        db.execute('INSERT INTO batch VALUES(?,?,NULL,?)',
                   (base,data,digest(stream,base,data)))
        db.execute('UPDATE control SET queued=?',(base+len(data)//3,))
        snapshot(db)
        return True


def parse(reply, count):
    require(type(reply) is bytes)
    label,sep,values = reply.partition(b' ')
    require(label in (b'ACTIONS',b'RECEIPT') and sep==b' ')
    require(len(values)==count and set(values)<=set(b'012345'))
    return label,values


def advance(path, exchange, checkpoint=lambda phase:None, progress=None):
    # Keep a single writer across both bounded, dedicated sessions. A dead
    # process releases the OS lock. A live stalled bridge needs a supervisor.
    with transaction(path) as db:
        stream,rows = snapshot(db)
        known = progress.preflight(stream,rows) if progress is not None else None
        pending = next((row for row in rows if row[2] is None),None)
        if pending is None:
            return None
        base,data,_ = pending
        request = frame(stream,base,data)
        n = len(data)//3
        checkpoint('before-send')
        query = request
        if progress is not None:
            header = b'AX37'+request[4:-2]
            query = header+bytes([sum(header)%256,10])
        label,first = parse(exchange(query if known is not None else request),n)
        if known is not None:
            require(label==b'RECEIPT' and first==known)
        checkpoint('after-reply')
        label,again = parse(exchange(query),n)
        require(label==b'RECEIPT' and first==again)
        if progress is not None:
            progress.confirm(stream,rows,first,checkpoint)
        changed = db.execute('UPDATE batch SET actions=?,digest=? WHERE base=? AND actions IS NULL',
                             (first,digest(stream,base,data,first),base))
        require(changed.rowcount==1)
        checkpoint('mid-transaction')
        require(db.execute('UPDATE control SET resolved=? WHERE resolved=?',
                           (base+n,base)).rowcount==1)
        snapshot(db)
    checkpoint('after-commit')
    return base,n


def bridge(request):
    # Hex framing is confined to the test relay. Only a binary AX31 or AX37
    # request crosses COM1; no keyboard commands, labels or path names.
    print('TX',request.hex(),flush=True)
    answer = sys.stdin.buffer.readline(220)
    require(answer.endswith(b'\n'))
    return answer[:-1]


def main(path, checkpoint=lambda phase:None, progress=None):
    try:
        result = advance(path,bridge,checkpoint,progress)
    except (OSError,sqlite3.Error,ValueError):
        print('HOLD',flush=True)
        return 2
    print('IDLE' if result is None else 'COMMIT %d %d'%result,flush=True)
    return 0


if __name__=='__main__':
    if len(sys.argv)!=2:
        raise SystemExit('usage: sender.py EXISTING_QUEUE')
    raise SystemExit(main(sys.argv[1]))
