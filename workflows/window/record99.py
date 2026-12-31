"""Synthetic fixtures. No in-place conversions and no physical media."""
from record83 import both
from record94 import volumes as original
from record92 import sets
import record92 as m

assert __debug__
m.CASES.update(quiet99=('1141','A00V B00V',''),ten99=('4411','A00F B01F A02V B03V A04F B05F A06V B07V A08F B09F',''))
def version(body,path):
    output=[]
    for v in body:
        b=bytearray(v)
        for n in range(1,21):
            raw=v[512*n:512*(n+1)]
            if not any(raw):continue
            assert both(raw[:256])==raw
            p=bytearray(raw[:256])
            work=p[:8]==b'AX83LOG1'
            assert work or p[:8] in (b'AX83ASK1',b'AX83ACK1',b'AX92USE1')
            p[2:4]=b'99'
            count=(n+1)//2 if work else p[18]
            assert len(path)>=count>=1
            word=0
            for c in path[:count]:
                word=word*8+1+'WGOMwg'.index(c)
            start=50 if work else 195
            assert not any(p[start:start+4])
            p[start:start+4]=word.to_bytes(4,'little')
            b[n*512:n*512+512]=both(p)
        output.append(bytes(b))
    return tuple(output)


def fixture(t,name='compat',k=None,step=0,path=None):
    body,state=sets(t,name,k=k,step=step)
    if path is None:path='O'*10
    return version(body,path),state


def volume(path,t,name,learned,k,manual=0,sealed=False):
    if name=='veto' and sealed:
        return fixture(t,name,step=5,path=path)
    body,state=original(t,name,learned,k,manual,sealed)
    return version(body,path),state


def join(first,second):
    if first is None:return second
    proof=first[4][512:768]
    assert proof[:8]==b'AX99USE1'
    stamp=b'A991'+proof[195:199]+proof[18:19]+proof[34:39]+proof[41:42]+proof[184:185]
    stamp+=b''.join(proof[j:j+3] for j in range(48,128,8))+proof[185:195]
    assert len(stamp)==56
    result=[]
    for a,b in zip(first,second,strict=True):
        assert a[:512]==b[:512] and not any(a[10752:]) and not any(b[10752:])
        out=bytearray(a)
        for n in range(1,21):
            raw=b[512*n:512*(n+1)]
            if not any(raw):continue
            assert raw==both(raw[:256]) and not any(raw[200:256])
            out[(20+n)*512:(21+n)*512]=both(raw[:200]+stamp)
        result.append(bytes(out))
    return tuple(result)
