"""Rebuild the expected records and every visible line without the keyboard harness."""
from pathlib import Path
import json,sys,re
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from hashlib import sha256
from audit94 import Shift,SOURCES,mirror,NONE,KNOWN,IDLE,FAIL,REFUSE,expected,digest
from audit97 import closed,combine,field

assert __debug__
PIN='4674bfbfd1cacf8fc2edf73df8d5b6ae9416154da81b3501563f11d883e6fb09'
TRIALS=[('plain','renew'),('manual','plain'),('veto','veto'),('veto','manual'),
        ('tie-manual','tie-renew'),('quiet98','quiet98'),('ten98','ten98'),
        ('compat','other')]+[('quiet98',n+'98') for n in ('different','seq','order','due','count')]+[('plain','otherSize98')]
SOURCES.update(tie98=('1142','A00D B01F B02V A03D'),
    plainquiet98=('1141','A00V B00V'),plaindifferent98=('1141','A00D B00V'),
    plainseq98=('1141','A01V B00V'),plainorder98=('1141','B00V A00V'),
    plaindue98=('1142','A00V B00V'),plaincount98=('1141','A00V B00V B01V'),
    plainotherSize98=('1151','B00C B01V A09F'),
    plainten98=('4411','A00F B01F A02V B03V A04F B05F A06V B07V A08F B09F'),
    plaincompat=('4387','B00C A09F B09D A10C A10C A10V B10D A11V'),
    plainother=('4387','B00C A09F B09D A10C A10C A10F B10D A11V'))


def plan(t,key):
    name,order={'plain':('plain','312'),'renew':('timing','123'),'manual':('timing','132'),
        'veto':('veto','12'),'tie-manual':('tie98','2143'),'tie-renew':('tie98','2314'),
        'compat':('plaincompat','24568137'),'other':('plainother','24568137'),
        'ten98':('plainten98',[1,3,5,7,9,2,4,6,8,10]),'order98':('plainorder98','21'),
        'count98':('plaincount98','123'),'otherSize98':('plainotherSize98','312')}.get(key,('plain'+key,'12'))
    s=Shift(t,name,order)
    while s.k<s.n:
        if s.k==1 and key.endswith('manual'):s.manual=1
        s.grant()
    return s


def screen(a,b):
    z=['']*25
    z[1]='AXIOM   /   LOCAL ACCEPTANCE ONLY               SHIFT 2  SEED 98'
    z[5]='Policy: original now. Checked local history only. No new approval.'
    z[21]='C refresh   Esc close   F9 menu   F10 stop    Snapshot, not a live feed.'
    if (a.row,a.events)!=(b.row,b.events):
        z[3]='Different inputs. No comparison.'
        return z,'ineligible'
    assert a.proposals==b.proposals
    totals=[]
    for i,s in enumerate((a,b)):
        # The SQLite monitor identifies notices; arrival prefix determines release.
        slots=[s.order.index(j)+1 for j in range(s.n)]
        losses=[max(0,max(slots[:j+1])-s.row[2+s.job[j]]) for j,_ in s.proposals]
        order=''.join('%X'%(j+1) for j in s.order)
        totals.append(sum(losses))
        z[8+4*i]=f'Shift {i+1}   Order {order}   Manual {s.switch:02d}   Veto {int(s.veto):02d}   Swap requested {int(s.request):02d}'
        z[9+4*i]=f'Notices {len(losses):02d}   Late {sum(v>0 for v in losses):02d}   Total late steps {sum(losses):02d}'
    value='equal' if totals[0]==totals[1] else 'lower' if totals[0]>totals[1] else 'higher'
    z[3]='Shift 2: '+value+' total lateness.'+(' Check late counts.' if value=='equal' else '')
    z[17]='Order uses input positions (A = 10). Manual and veto: 00 means none.'
    z[18]='Late steps count reports past deadline at release, not elapsed time.'
    return z,value


def disks(a,b):return combine(closed(a),field(a),closed(b))


def audit(path):
    assert sha256(Path('build/history98.img').read_bytes()).hexdigest()==PIN
    rows=iter(map(json.loads,Path(path).read_text().splitlines()))
    assert next(rows)==dict(kind='begin',pin=PIN)
    score=Counter()
    tags=set()
    def take(kind):
        x=next(rows)
        t=x['tag']
        assert x['kind']==kind and t not in tags and re.fullmatch('[0-9A-F]{8}',t)
        tags.add(t)
        score[kind]+=1
        return x,t
    idle=[0,0,0,IDLE,0,0]
    for first,second in TRIALS:
        x,t=take('snapshot')
        a,b=plan(t,first),plan(t,second)
        if first=='compat':assert a.events!=b.events and a.proposals==b.proposals
        z,value=screen(a,b)
        score[value]+=1
        assert x==dict(kind='snapshot',tag=t,first=first,second=second,screen=z,media=digest(disks(a,b)),
                       receipt=idle,writes=NONE),(first,second,[j for j in range(25) if z[j]!=x['screen'][j]])
    for case in ('old-work','old-seal','second-work','second-seal','partial','replace-first','replace-second'):
        x,t=take('invalid')
        a,b=plan(t,'plain'),plan(t,'renew')
        body=disks(a,b)
        if case=='replace-first':after=disks(plan(t,'manual'),b)
        elif case=='replace-second':after=disks(a,plan(t,'manual'))
        elif case=='partial':
            # A reservation and matching review intents but no review seals.
            after=body[:2]+tuple(v[:22*512]+bytes(len(v)-22*512) for v in body[2:4])+body[4:]
        else:
            unit,lba={'old-work':(0,1),'old-seal':(4,1),'second-work':(1,21),'second-seal':(4,21)}[case]
            data=bytearray(body[unit])
            data[lba*512]^=1
            after=body[:unit]+(bytes(data),)+body[unit+1:]
        assert x['screen'].startswith(REFUSE)
        assert x==dict(kind='invalid',tag=t,case=case,key='esc' if case in ('partial','replace-first') else 'c',
              shown=case!='old-work',before=digest(body),after=digest(after),screen=x['screen'],
              receipt=[0,0,0,FAIL,0,0],writes=NONE),case
    for i,j,k in ((0,0,5),(0,1,5),(0,2,5),(1,0,5),(1,2,5),(1,1,0),(1,1,3)):
        x,t=take('outside')
        s=plan(t,'compat')
        body=combine(closed(s),field(s),expected(t,step=k)[0])
        text=('Sealed copies.' if j==2 else KNOWN) if k==5 else ('Verified shift.' if not k else 'HOLD.')
        assert x['screen'].startswith(text)
        assert x==dict(kind='outside',tag=t,lane=i,role=j,level=k,screen=x['screen'],
                       receipt=idle,writes=NONE,media=digest(body))
    assert next(rows)=={'kind':'end'} and next(rows,None) is None
    assert dict(score)==dict(snapshot=14,lower=1,higher=1,equal=4,ineligible=8,invalid=7,outside=7)
    print(json.dumps(dict(score),sort_keys=True))


if __name__=='__main__':
    arg,=sys.argv[1:]
    audit(arg)
