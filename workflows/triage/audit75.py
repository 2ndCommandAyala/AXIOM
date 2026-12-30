"""Reconstruct the expected sectors from the fixed four-event fixture."""
from hashlib import sha256
from pathlib import Path
import json,sys

assert __debug__
GUEST='10d7f61b922eb72d3ff4ce89f6ad029d385f1cb3e333031f12314f2f97fd2840'
RECOVERY='a80a2bd9f04d6da49b63f6648c7fbf99ccaf5472f78364bd39ed5296b50512dd'
# Canonical tuples: job, composite ID, observation, eight times next level + action.
BASE=[(1,0,2,19),(0,9,1,11),(1,9,3,18),(0,10,2,20)]


def hashes(events,done=None,backup=False):
    sectors=[]
    for n in range(1,len(events)+1):
        data=bytes(v+1 for e in events[:n] for v in e)
        for inverse in (False,True):
            for j in range(2):
                payload=([b'AX74EVNT',b'AX74KEEP'][j]+bytes([n])+data).ljust(511,b'\0')+b'\x74'
                sectors.append(bytes(255-v for v in payload) if inverse else payload)
    if backup:
        body=(b'AX75SAFE'+bytes([n])+data).ljust(511,b'\0')+b'\x75'
        raw=b'AXIOM75-SAFE-0000001 DISPOSABLE QEMU ONLY 75'.ljust(512,b'\0')+body+bytes(v^255 for v in body)
        return sha256(raw.ljust(1<<20,b'\0')).hexdigest()
    if done is not None:
        for i in range(len(sectors)-done):
            sectors[i]=bytes(512)
    disks=[]
    for j,label in enumerate([b'BASE',b'KEEP']):
        header=b'AXIOM74-'+label+b'-0000001 DISPOSABLE QEMU ONLY 74'
        raw=header.ljust(512,b'\0')+b''.join(sectors[j::2])
        disks.append(sha256(raw.ljust(1<<20,b'\0')).hexdigest())
    return disks


def audit(path):
    rows=iter(json.loads(line) for line in path.read_text().splitlines())
    r=next(rows)
    assert (r['kind'],r['guest'],r['recovery'])==('roundtrip',GUEST,RECOVERY)
    assert r['events']==[['ab'[j],k,s] for j,k,s,_ in BASE]
    assert r['original']==r['recovered']==hashes(BASE)
    assert r['archive']==hashes(BASE,backup=True)
    assert r['next_event']==['a',11,0] and r['final']==[12,0,10,2,5,4,5,8]
    assert r['after_recovery']==hashes(BASE+[(0,11,0,5)])
    print('4-event backup/restore ms',r['backup_ns']/1e6,r['restore_ns']/1e6)
    for n in (1,24):
        r=next(rows)
        assert (r['kind'],r['events'],r['sectors'])==('size',n,n*4)
        # Repeating V,F,C,D: first V is quiet, later V recover from critical.
        events=[(0,i,i%4,(5,11,20,18)[i%4] if i else 0) for i in range(24)]
        assert r['volumes']==hashes(BASE[:1] if n==1 else events)
        print('events',n,'restore ms',r['restore_ns']/1e6)
    for n in range(1,17):
        if n<=2:
            assert next(rows)==dict(kind='backup-cut',n=n,remaining=2-n)
        assert next(rows)==dict(kind='restore-cut',n=n,remaining=16-n,refused_by_normal=n<16,disks=hashes(BASE,n))
    assert next(rows)==dict(kind='passed',group='cuts',recovery=37,normal=31,image=RECOVERY)
    assert not list(rows)
    print('Archive, full volumes, 16 restore cuts and both backup cuts matched.',sha256(path.read_bytes()).hexdigest())


if __name__=='__main__':
    audit(Path(sys.argv[1]))
