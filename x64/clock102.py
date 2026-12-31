"""One attempt per entry. A rejected proposal is a result, not a retry."""
import device101 as old
import device102 as new
from device96 import halt
from time import monotonic_ns
from hashlib import sha256
from struct import unpack_from
from device102 import r,q,ZERO,tag,fixture
assert __debug__
# Four pairs for each source; both paths appear first twice per source.
ORDER='l18 h81 l81 h18 h81 l18 h18 l81'
def sha(x):return sha256(x).hexdigest()
def wait(g,k,prompt):
    start=monotonic_ns()
    g.key(k)
    z=g.wait(lambda z:z[3].startswith((prompt,'Lisp time expired.','Lisp result refused.')))
    return z[3],(monotonic_ns()-start)//1000
def run(i,key,width):
    dev=old if width=='1' else new
    t=tag()
    with dev.machine(t,fixture(t,k=0)[0]) as g:
        dev.blank(g)
        r.key(g,key,'Read source.')
        state,build=wait(g,'f6','Compiled twice.')
        compile_ticks=elapsed=0
        compiler=program=values=''
        if state.startswith('Compiled twice.'):
            buf=g.read(0x19000,0xd00)
            assert r.u32(buf,0)==5 and not any(q.data(g)[0x400:0xc00])
            compile_ticks=r.u32(buf,8)
            def product(i):
                n=int.from_bytes(buf[i:i+2],'little')
                assert 0<n<=640
                return sha(buf[i+2:i+2+n])
            compiler,program=product(768),product(1536)
            state,elapsed=wait(g,'e','Table ready.')
        d=q.data(g)
        arms=r.u32(d,0x234)
        complete=state.startswith('Table ready.')
        assert d[0x211]==(11 if complete else 0) and not d[0x218] and not d[0x23d]
        assert not any(d[0x400:0x800]) and not r.u32(d,0x238)
        raw=g.read(0x19000,4096)
        assert not any(g.read(0x18000,4096))
        if complete:
            assert arms==r.u32(raw,0)==5+1024//int(width)
            assert raw[0x900:0xd00]==d[0x800:0xc00]
            values=sha(d[0x800:0xc00])
        else:
            assert not any(raw[:0xf00]) and not any(d[0x800:])
        ticks,peak=unpack_from('<II',raw,8)
        r.saved(g,g.bodies,ZERO)
        r.safe(g)
        r.emit('attempt',index=i,tag=t,source=key,width=int(width),build_us=build,evaluate_us=elapsed,
               completed=complete,compiler=compiler,program=program,table=values,
               build_ticks=compile_ticks,ticks=ticks,peak=peak,arms=arms,status=state,
               vec=r.u32(d,0x100),late=d[0x210],last=int.from_bytes(d[0x232:0x234],'little'),
               receipt=list(unpack_from('<8I',raw,0xf00)),writes=g.delta)
        g.key('f10')
        halt(g,g.bodies,ZERO,arms)
        assert not any(g.read(0x18000,8192))
if __name__=='__main__':
    r.emit('begin',single=old.PIN,grouped=new.PIN,order=ORDER)
    for i,pair in enumerate(ORDER.split()):
        for j,width in enumerate(pair[1:]):run(2*i+j,pair[0],width)
    r.emit('end')
