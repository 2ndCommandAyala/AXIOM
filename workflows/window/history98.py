"""Independent offline policy-history baseline. Trust neither the displayed current policy nor a model."""
from pathlib import Path
from copy import deepcopy
import json,sys
sys.path.insert(0,str(Path('workflows/window').resolve()))
from audit97 import Shift,ORDER,PLANS,closed,field,combine,digest,PIN,IDLE
from reference80 import monitor,observe

assert __debug__


def calculate(t,op):
    s=Shift(t,op,ORDER[op])
    if op=='manual':
        s.grant()
        s.manual=1
    while s.k<s.n:s.grant()
    actions,notices,_,_=observe(monitor.load_policy(),s.events)
    positions=[s.order.index(i)+1 for i in range(s.n)]
    visible=[max(positions[:i+1]) for i in range(s.n)]
    assert list(s.text[37:32+8*s.n:8])==visible
    late=[]
    for i,(letter,seq,what) in notices:
        assert what==actions[i]
        late.append(max(0,visible[i]-s.row[2+'AB'.index(letter)]))
    assert len(late)==s.text[23]
    return s,(len(late),sum(n>0 for n in late),sum(late))


def compatible(a,b):
    key=lambda s:(s[2],s[18:23],tuple(s[i:i+3] for i in range(32,32+s[2]*8,8)))
    return key(a)==key(b)


def main(path):
    rows=iter(map(json.loads,path.read_text().splitlines()))
    report=[]
    for pair in PLANS:
        x,y=next(rows),next(rows)
        t=x['tag']
        (a,l),(b,r)=[calculate(t,name) for name in pair]
        body=combine(closed(a),field(a),closed(b))
        for j,(record,s) in enumerate([(x,a),(y,b)]):
            assert record['title'].endswith('SHIFT '+str(j+1)+'  SEED 97')
            assert record['flags'].startswith('Policy: original')
            assert record['status'].startswith('Already accepted.')
            assert record==dict(kind='read',pin=PIN,tag=t,lane=j,title=record['title'],
                flags=record['flags'],status=record['status'],state=s.text.hex(),
                rows=s.rows,media=digest(body),receipt=[0,0,0,IDLE,0,0])
        if compatible(a.text,b.text):
            assert a.proposals==b.proposals
            for i in [2,18,19,20,21,22]+[32+j*8+k for j in range(a.n) for k in range(3)]:
                changed=bytearray(b.text)
                changed[i]^=1
                assert not compatible(a.text,changed)
            report.append((l,r,'less' if l[2]>r[2] else 'more' if l[2]<r[2] else 'equal'))
        else:report.append(None)
    assert next(rows,None) is None
    assert report==[((3,2,3),(3,1,1),'less'),((3,1,2),(3,2,3),'more'),None,((2,1,1),(2,1,1),'equal')]
    print(json.dumps(report))


if __name__=='__main__':main(Path(sys.argv[1]))
