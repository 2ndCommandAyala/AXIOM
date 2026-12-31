"""Cold recovery medium: inspect only, review, withdraw, stop and refuse."""
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic_ns as now
from struct import unpack
import link103_test as a
from link103_test import v,p,c,d,FULL,Lab

assert __debug__
IMAGE=Path('build/original104.img').read_bytes()
PIN=a.digest(IMAGE)
assert PIN=='8c945d1ee5c4572ec2b4a75f3ead5bedcd71b0c6d0353996783edf27b3c8ad69'
assert not any(IMAGE[0x2400:0x4800])
assert b'Select a saved version' not in IMAGE and b'CHECKED RULE' not in IMAGE
REFUSED='Recovery refused. Preserve all drives.'
PHASE=['Unsent proposal.', 'Incomplete offer.', 'Offer sealed. Await peer.',
       'Incomplete peer publication.', 'Acceptance visible. Need fresh reply.',
       'Incomplete receipt. Need fresh reply.']

class Recovery:
    def __init__(self,bodies):
        self.bodies=bodies
        self.paths=[]
    def attach(self,root,args):
        assert args[args.index('-nic')+1]=='none'
        for i,b in enumerate(self.bodies):
            path=root/f'raw{i}'
            self.paths.append(path)
            if b is None:
                continue
            with path.open('xb') as fd:
                fd.write(b)
            ser=v.IDS[i] if i<2 else a.IDS[0]
            args+=['-drive',f'file={path},if=none,format=raw,id=r{i},cache=writethrough',
                   '-device',f'ide-hd,drive=r{i},bus=ide.{int(i>0)},unit={int(i!=1)},serial={ser}']
    def check(self,g):
        stats={z['device']:z['stats'] for z in g.call('query-blockstats') if z.get('device')}
        assert 'book' not in stats and 'seen' not in stats
        for i,(path,b) in enumerate(zip(self.paths,self.bodies,strict=True)):
            if b is None:
                assert not path.exists() and 'r'+str(i) not in stats
            else:
                assert path.read_bytes()==b and 'r'+str(i) in stats
        assert all(z['wr_operations']==z['wr_bytes']==0 for z in stats.values())
        isolated(g)

def isolated(g):
    pt=unpack('<2048Q',g.read(0x1000,16384))
    assert all(not x&4 for x in pt)
    assert all(not pt[1536+i] for i in (12,272,274,276))
    for i in range(16,20):
        assert pt[1536+i]&~96==4096*i+1
    assert not any(g.read(0x100100,128)) and not any(g.read(0x100df0,112))
    assert not any(g.read(0x115000,4096*2))
    assert not any(g.read(0x100234,4))

def display(g,b,n,u):
    _,r=p.wait(g,1,'INSPECT')
    count=n//4
    m=(0,1,2,2,3,3,4)[count]
    assert r[4].split()==['Shift:',b.label.decode()]
    assert r[5].split()==f'Complete events: {count} Proposals: {m} Pending sectors: {n%4}'.split()
    if n%4:
        assert 'Not committed.' in r[7]
        j,k,s=v.ADMITTED[count]
        assert r[8].split()[:4]==c.label(j,k) and r[8].split()[4]==p.SIGNALS[s].upper(),r
    else:
        assert r[7]=='No pending input.' and not r[8]
    assert r[10].split()==f'Offers: {(u+4)//6} Accepted: {(u+2)//6} Receipts: {u//6}'.split()
    assert r[12]==('No outstanding proposal.' if u==6*m else PHASE[u%6])
    assert 'Peer private progress unknown' in r[15]
    if u//6<m:
        j,k,act=v.NOTICES[u//6]
        assert r[13].split()==c.label(j.lower(),k)+[act.upper(),'Notice:',str(1+u//6)]
    else:
        assert not r[13]
    return r

def probe(n,u,mode):
    with TemporaryDirectory() as tmp:
        b=Lab(tmp)
        pair=v.pair(b.label,FULL,n)
        mail=a.volume(b.label,u)
        files=list((*pair,mail))
        if mode.startswith('missing'):
            files[int(mode[-1])]=None
        elif mode=='wrong':
            files[2]=a.volume(b'Z'+b.label[1:],u)
        elif mode=='conflict':
            files[2]=a.volume(b.label,u,notices=(('B',1,'open'),)+v.NOTICES[1:])
        elif mode=='damaged':
            files[1]=files[1][:800]+b'\x03'+files[1][801:]
        elif mode=='gap':
            files[0]=v.pair(b.label,FULL,6)[0]
        dev=Recovery(files)
        start=now()
        with p.desk.boot(IMAGE,scratch_disk=dev) as g:
            if mode in ('inspect','review','original'):
                rows=display(g,b,n,u)
                elapsed=now()-start
                dev.check(g)
                assert not any(p.observe(g))
                g.key('f8')
                _,review=p.wait(g,2,'START ORIGINAL')
                assert review[4:18]==rows[4:18]
                dev.check(g)
                if mode=='original':
                    g.key('y')
                    c.verify(g,v.Model(v.ADMITTED[:n//4]))
                    if n%4:
                        g.key('f7')
                        p.wait(g,11,'PENDING')
                        g.key('esc')
                        c.verify(g,v.Model(v.ADMITTED[:n//4]))
                    else:
                        g.side='shift'
                        b.used=u
                        v.outbox(g,b)
                elif mode=='inspect':
                    g.key('esc')
                    assert display(g,b,n,u)==rows
                dev.check(g)
                g.key('f10')
                d.halt(g,a.STOP)
                screen=rows[4:18]
            else:
                d.halt(g,REFUSED)
                elapsed=now()-start
                screen=[REFUSED]
            dev.check(g)
            v.emit('inspection',mode=mode,elapsed=elapsed,n=n,u=u,label=b.label.decode(),image=PIN,
                   screen=screen,drives=[a.digest(f) if f else None for f in files],writes=0)

if __name__=='__main__':
    for n in range(8,13):
        probe(n,12,'inspect')
    for u in range(12,19):
        probe(24,u,'review')
    for n in range(8,13):
        probe(n,12,'original')
    probe(24,16,'original')
    for name in ('missing0','missing1','missing2','wrong','conflict','damaged','gap'):
        probe(24,16,name)
    probe(8,13,'ahead')
