"""Use real keys, read both x86 return frames. Never write guest RAM."""
from pathlib import Path
from struct import unpack
from hashlib import sha256
import sys,json
import desk_test as d
sys.path.insert(0,str(Path('workflows/window').resolve()))
from learn77 import infer,features
assert __debug__
IMAGE=Path('build/constrain77.img').read_bytes()
TREE=json.loads(Path('workflows/window/tree77.json').read_text())
TABLE=bytes(infer(TREE,features(a,b,x,y)) for a in range(1,5) for b in range(1,5)
            for x in range(1,9) for y in range(1,9))
AB=bytes(1024)
assert sum(TABLE)==64 and TABLE[24]==1 and TABLE[1022]==0
READY='Baseline ready. No proposal.'
ASK='All 4096 checks passed. Y activates. Esc cancels.'
REFUSE='Policy refused. Incumbent retained.'
RUN='Both user tasks returned.'
HALT='STOPPED. Cold boot required.'
logs=[]


def state(g,msg,table,proposals,returned):
    rows=g.wait(lambda r:r[3]==msg and 'simulation only' in r[12])
    assert rows[5]=='Policy: '+('original' if table==AB else 'learned'),rows
    mem=g.read(0x100000,4096)
    assert mem[0x400:0x800]==table
    assert mem[0x800:0xc00]==(TABLE if msg==ASK else AB)
    assert mem[0x211]==(1 if msg==ASK else 2 if msg==HALT else 0)
    assert mem[0x218]==int(table==TABLE)
    assert int.from_bytes(mem[0x228:0x22c],'little')==proposals
    assert int.from_bytes(mem[0x21c:0x220],'little')==returned
    pt=unpack('<2048Q',g.read(0x1000,0x4000))
    assert not any(p&4 for p in pt) and not pt[1536+272] and not pt[1536+274]
    assert not any(g.read(0x110000,4096)) and not any(g.read(0x112000,4096))
    return mem


def trial(incumbent):
    with d.boot(IMAGE) as g:
        table=AB
        proposals=returned=0
        state(g,READY,table,0,0)
        def key(k,msg,active=None):
            nonlocal table,proposals,returned
            old=g.screen()[3]
            assert msg!=old
            g.key(k)
            if k in ('v','c','m','s','t'):
                proposals+=1
            if k in ('d','f'):
                returned+=2
            if active is not None:
                table=active
            mem=state(g,msg,table,proposals,returned)
            event=unpack('<16Q',mem[256:384])
            if k in ('v','c','m','s','t'):
                assert event[0]==(40 if k=='t' else 32)
                assert event[3]==51 and event[6]==59
                assert event[7]==(0 if k=='t' else 1023 if k=='s' else 1024)
                assert event[8]&~0x60==0x110005
                assert event[9]&~0x60==(1<<63)|0x112007
            error=int.from_bytes(mem[0x220:0x224],'little')
            if k in ('c','m'):
                assert error==(1023 if k=='c' else 1026)
            sequence=''
            if k in ('d','f'):
                ix=24 if k=='d' else 1022
                assert int.from_bytes(mem[0x22c:0x230],'little')==ix
                expected=b'BA' if table[ix] else b'AB'
                assert mem[0x214:0x216]==mem[0x224:0x226]==expected
                for i,offset in enumerate((0x300,0x380)):
                    f=unpack('<16Q',mem[offset:offset+128])
                    assert f[:4]==(32,0,0x110007,51) and f[5:8]==(0x113000,59,expected[i]),f
                    assert f[8]&~0x60==0x110005 and f[9]&~0x60==(1<<63)|0x112007
                sequence=expected.decode()
                assert g.screen()[7]=='Last task returns: '+sequence
            logs.append([k,msg,proposals,returned,sha256(table).hexdigest(),sequence])
        key('d',RUN)
        key('v',ASK)
        key('esc','Cancelled. No change.')
        if incumbent:
            key('v',ASK)
            key('y','Learned policy active.',TABLE)
            key('d',RUN)
        for k,result in [('c',REFUSE),('m',REFUSE),('s','Incomplete policy. Incumbent retained.'),
                         ('t','Proposer stopped. Incumbent retained.')]:
            key(k,result)
            key('d',RUN)
        key('v',ASK)
        key('f4','Original policy restored.',AB)
        key('d',RUN)
        key('v',ASK)
        key('y','Learned policy active.',TABLE)
        key('f',RUN)
        key('f4','Original policy restored.',AB)
        key('d',RUN)
        key('v',ASK)
        key('f10',HALT,AB)
        g.key('y')
        state(g,HALT,AB,proposals,returned)
        print(json.dumps(dict(checked=incumbent,image=sha256(IMAGE).hexdigest(),trace=logs)),flush=True)
        logs.clear()


if __name__=='__main__':
    trial(True)
    trial(False)
    with d.boot(IMAGE) as g:
        state(g,READY,AB,0,0)
        g.key('v')
        state(g,ASK,AB,1,0)
        g.key('y')
        state(g,'Learned policy active.',TABLE,1,0)
    with d.boot(IMAGE) as g:
        state(g,READY,AB,0,0)
    print('Cold boot restored AB. No model call.')
