"""Trusted, separately held receipt record for an immutable synthetic queue."""
from contextlib import contextmanager
from ctypes import CDLL, c_char_p, c_int, c_uint
import fcntl
from hashlib import sha256
import os
from pathlib import Path
from struct import pack
import tempfile

if __name__=='__main__':
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parent))
import restore
import sender

CORE=CDLL(str(Path(__file__).resolve().parents[2]/'build/progress.so'))
CORE.progress_valid.argtypes=[c_char_p,c_uint]
CORE.progress_valid.restype=c_int
CORE.progress_match.argtypes=[c_char_p,c_uint]*3
CORE.progress_match.restype=c_uint
check=restore.check


def encode(key,batches):
    rows=b''.join(row[1] for row in batches)
    actions=b''.join(row[2] or b'' for row in batches)
    ends=bytes(start+len(data)//3 for start,data,_ in batches)
    data=(pack('<IBBB9x',key,len(rows)//3,len(actions),len(ends))+
          rows.ljust(600,b'\0')+actions.ljust(200,b'\0')+ends.ljust(208,b'\0'))
    check(len(data)==1024 and CORE.progress_valid(data,len(data)))
    return data


def sealed(data):
    return data+sha256(data).digest()


def read(path):
    wire=restore.read_regular(path)
    data=wire[:1024]
    check(len(wire)==1056 and sealed(data)==wire and CORE.progress_valid(data,1024))
    return data


def provision(directory,source):
    # Explicit enrollment only; recovery and the sender never call this.
    with sender.transaction(source) as db:
        data=encode(*sender.snapshot(db))
        check(data[5]==0)
        directory=Path(directory)
        directory.mkdir(mode=0o700)
        with (directory/'confirmed').open('xb') as f:
            check(f.write(sealed(data))==1056)
            f.flush()
            os.fsync(f.fileno())
        sync_dir(directory)
        sync_dir(directory.parent)


def sync_dir(path):
    fd=os.open(path,os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


@contextmanager
def locked(directory):
    # Stable directory lock survives atomic replacement of the data file.
    root=Path(directory)
    fd=os.open(root,os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        path=root/'confirmed'
        yield Record(path,read(path))
    finally:
        os.close(fd)


class Record:
    def __init__(self,path,current):
        self.path,self.current=path,current

    def preflight(self,stream,batches):
        q=encode(stream,batches)
        p=self.current
        check(p[:5]==q[:5] and p[6:616+q[5]]==q[6:616+q[5]] and p[816:]==q[816:])
        check(q[5]<=p[5])
        if p[5]==q[5]:
            return None
        pending=next((data for _,data,actions in batches if actions is None),None)
        check(pending is not None and p[5]==q[5]+len(pending)//3)
        return p[616+q[5]:616+p[5]]

    def confirm(self,stream,batches,values,checkpoint):
        known=self.preflight(stream,batches)
        if known is not None:
            check(known==values)
            return
        i=next(i for i,row in enumerate(batches) if row[2] is None)
        new=list(batches)
        base,data,_=new[i]
        check(len(values)*3==len(data))
        new[i]=(base,data,values)
        after=encode(stream,new)
        check(after[5]>self.current[5] and read(self.path)==self.current)
        # Stale temporary files are never read on startup.
        with tempfile.NamedTemporaryFile(dir=self.path.parent,prefix='.pending-',delete=False) as f:
            check(f.write(sealed(after))==1056)
            f.flush()
            os.fsync(f.fileno())
        checkpoint('progress-staged')
        os.replace(f.name,self.path)
        sync_dir(self.path.parent)
        check(read(self.path)==after)
        self.current=after
        checkpoint('progress-committed')


def run(source,directory,checkpoint=lambda phase:None):
    try:
        with locked(directory) as record:
            return sender.main(source,checkpoint,record)
    except (ValueError,OSError):
        print('HOLD',flush=True)
        return 2


def qualify(database,media,current):
    info=restore.inspect_pair(database,media)
    q=encode(*restore.queue(database))
    check(CORE.progress_match(media,len(media),q,len(q),current,len(current))==info.generation)
    return info


def stage(source,disk,destination,directory):
    # Never create a missing record from a backup. Keep the supervisor lock
    # through the entire check and creation of the paused pair.
    with locked(directory) as record:
        info,db,media=restore.load_pair(source,disk)
        check(qualify(db,media,record.current)==info)
        return restore.stage_bytes(db,media,destination)


if __name__=='__main__':
    import sys
    if len(sys.argv)!=3:
        raise SystemExit('usage: progress.py EXISTING_QUEUE EXISTING_DIRECTORY')
    raise SystemExit(run(sys.argv[1],sys.argv[2]))
