"""Can the initial and resumed sources differ without changing a single saved byte?"""
import sys
from time import sleep
from pathlib import Path
from hashlib import sha256
from struct import unpack_from
sys.path.insert(0,str(Path('x64').resolve()))
from device98 import q,r,m,select,change,one,machine,pc,tag,quiet,PIN,IMAGE
import two97_test as previous
from two97_test import mapping,FULL,close
previous.select=select

assert __debug__
PROGRAMS={'w':(16,'Learned','learned89.bin','f6b589e9e9f630ac739780f89b6d2015215c1d4208bc2f2c2f2443f66ab9f93d'),
          'g':(8,'Direct','rule89.bin','e7e660d65a753f86751051824524c58589986dda718412acc0a838a14667b202')}
def sha(data):return sha256(data).hexdigest()

def run(t,key,renew=False):
    code,name,file,pin=PROGRAMS[key]
    program=(Path('build')/file).read_bytes()
    assert program in IMAGE and sha(program)==pin
    snapshots=[]
    empty=m.sets(t,k=0)[0]
    r.emit('trial',tag=t,key=key,pin=PIN,blank=m.digest(empty),renew=renew)
    with machine(t,empty) as g:
        with mapping(None):
            q.start(g,t,'timing',True)
            r.key(g,key,r.POLICY)
            g.models+=1
            g.arms+=1
            d=q.verify(g,1,0,0)
            assert d[0x219]==code==r.u32(d,0x204)
            vec,err,ip,cs,flags,sp,ss,value=unpack_from('<8Q',d,0x100)
            off=ip-0x110000
            assert (vec,err,cs,ss,value)==(32,0,51,59,1024)
            assert 2<=off<=len(program) and program[off-2:off]==bytes([205,32])
            assert g.screen()[6].startswith('Proposal: '+name.lower()+' '+key.upper())
            r.key(g,'y',name+' policy active.')
            a=q.verify(g,0,1,0)
            assert a[0x21a]==code and r.u32(a,0x238)==2
            assert g.screen()[5].startswith('Policy: '+name.lower())
            r.emit('active',program=pin,code=code,offset=off,table=sha(a[0x400:0x800]),
                   status=g.screen()[5],checks=r.u32(a,0x238))
            for k in range(1,4):
                q.grant(g,k,0,1)
                snapshots.append(g.result)
                if k==1 and renew:
                    q.pause(g)
                    before=q.data(g)
                    assert not any(before[0x218:0x21b])
                    g.key('g')
                    sleep(.10)
                    assert q.data(g)==before
                    r.saved(g,g.result,g.delta)
                    assert q.resume(g,'renew',1)==1
                    d=q.data(g)
                    assert d[0x21a]==16 and r.u32(d,0x238)==4
                    r.emit('renewed',code=d[0x21a],table=sha(d[0x400:0x800]),state=g.expected.hex())
            state=g.expected
        change(g,'work')
        select(g,1,r.old.OFFER,state)
        r.key(g,'r',m.ASK)
        quiet(g,state)
        r.key(g,'y',r.old.LOCAL)
        sealed=one(t,'timing',True,3,0,True)[0]
        r.check(g,state)
        r.saved(g,sealed,FULL)
        snapshots.append(g.result)
        change(g,'sealed')
        assert g.returns==2 and g.total==[6,6,2,2,1]
        select(g,1,r.old.KNOWN,state)
        screen=g.screen()
        assert not q.data(g)[0x21a] and screen[5].startswith('Policy: original')
        g.key('f10')
        r.wait(g,'STOPPED. Cold boot required.')
        sleep(.06)
        assert 'HLT=1' in g.call('human-monitor-command',**{'command-line':'info registers'})
        r.safe(g)
        assert not any(g.read(0x114000,12288))
        d=q.data(g)
        assert not any(d[:0x211]) and d[0x211]==2 and not any(d[0x212:])
        r.media(g,g.bodies,g.total)
        g.terminal=True
        assert g.screen()[5]=='Verified sectors this boot: 00'
        assert g.total==[6,6,2,2,1] and g.bodies==sealed
    with pc(t,sealed) as g:
        select(g,1,r.old.KNOWN,state)
        assert screen==g.screen()
        close(g,sealed,r.NONE)
    r.emit('cold',media=m.digest(sealed),screen=screen)
    return snapshots,screen

if __name__=='__main__':
    t=tag()
    left,a=run(t,'w')
    right,b=run(t,'g')
    first,c=run(t,'w',True)
    second,d=run(t,'g',True)
    assert len(left)==len(right)==4 and all(len(x)==5 for x in left+right)
    assert left==right==first==second and a==b==c==d
    r.emit('equal',paths=4,points=len(left),disks=5,bytes_per_point=sum(map(len,left[-1])),tag=t)
