"""Check the corrected release receipt without the emulator or the guest code."""
from pathlib import Path
from hashlib import sha256
from statistics import median
import json,sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit75 import hashes,BASE

assert __debug__
IMAGE='cb238d109aef72cb94f562a25c62d0973297efb64e3bd25414b29c8bdf54d2f5'


def audit(path):
    stream=iter(json.loads(line) for line in path.read_text().splitlines())
    counts=[]
    def passed(name,r,n):
        assert next(stream)==dict(group=name,kind='passed',recovery=r,normal=n,image=IMAGE)
        counts.append((r,n))
    passed('prompts',16,0)
    t=next(stream)
    assert t['kind']=='compare' and len(t['boot_ns'])==32 and min(t['boot_ns'])>0
    print('boot-through-compare median ms',median(t['boot_ns'])/1e6)
    passed('repeat',32,0)
    passed('media',40,0)
    full=[(0,i,i%4,(5,11,20,18)[i%4] if i else 0) for i in range(24)]
    for events in (BASE[:1],BASE,full):
        r=next(stream)
        assert r['kind']=='roundtrip' and r['events']==len(events)
        assert r['archive']==hashes(events,backup=True)
        assert r['original']==r['recovered']==hashes(events)
        assert r['branch']==(hashes(BASE+[(0,11,0,5)]) if len(events)==4 else [])
        print(len(events),'events; backup/restore ms',r['backup_ns']/1e6,r['restore_ns']/1e6)
    assert next(stream)==dict(kind='stale',fresh_confirmation='escalate',result=hashes(BASE[:3]))
    passed('roundtrip',13,5)
    for n in range(1,17):
        if n<=2:
            assert next(stream)==dict(kind='backup-cut',n=n,remaining=2-n)
        assert next(stream)==dict(kind='restore-cut',n=n,remaining=16-n,refused_by_normal=n<16,disks=hashes(BASE,n))
    passed('cuts',37,31)
    assert not list(stream)
    print('recovery boots',sum(r for r,n in counts),'incident boots',sum(n for r,n in counts))
    print('all 15 incomplete restores refused; 16/16 final pairs recovered')
    print(sha256(path.read_bytes()).hexdigest())


if __name__=='__main__':
    audit(Path(sys.argv[1]))
