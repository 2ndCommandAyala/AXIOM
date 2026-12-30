"""Synthetic five-volume fixtures. File order BASE KEEP DESK COPY MARK."""
from record88 import CASES,files,digest
from record83 import both,SIZE
from hashlib import sha256
from pathlib import Path

assert __debug__
PIN='8b6ce0fc09eb71386f3150d5613052a58c35f87455fbefbde77ba906cadd5abf'
SERIAL='AXIOM92-MARK-0000001'
ASK='Reserve then accept locally?'
C='compat'
CASES.update(allow=('1141','A09F B00C','w'),veto=('1141','A09C B00C','w'),
    other=('4387','B00C A09F B09D A10C A10C A10F B10D A11V',''))
PARK=[
    'b15cd582c92c66601429ac795d23c1545c1c56bb8e3395320511f21549291c82',
    'adb144a6a91a26d4fee54696788a2566cadb8b2b6c5c435533b35ff7b5a6d19a',
    '1d0d82dfe6f43ca7faf5df00c675e6c784b0188fb0c9ee6d99f6f780a03140c8',
    '9452685cd0973d859a21e0181331e3066f0f29b9412dc8caaeac95c79629c256',
    '2cc54ace4c6531e35b470a0d3faf186900dc306df426465bb751427b33cc68b4',
]


def mark(tag,name=C,used=False):
    raw=(SERIAL+' DISPOSABLE QEMU ONLY 92'+tag).encode().ljust(512,bytes(1))
    if used:
        state=files(tag,name,CASES[name][2])[1]
        order=sorted(range(state[2]),key=lambda n:state[36+n*8])
        evidence=b'AX92USE1'+tag.encode()+state+b'\0'+bytes(i+1 for i in order)
        raw+=both(evidence.ljust(256,bytes(1)))
    return raw.ljust(SIZE,bytes(1))


def sets(tag,name=C,k=None,step=0):
    assert 0<=step<=5
    four,state=files(tag,name,CASES[name][2],k,progress=max(0,step-1))
    return four+(mark(tag,name,step>0),),state


def image(index=0):
    data=Path('build',f'park92_{index}.img' if index else 'outside92.img').read_bytes()
    assert sha256(data).hexdigest()==(PARK[index-1] if index else PIN)
    return data


def invalid(tag):
    clean=sets(tag)[0]
    short=sets(tag,k=7)[0]
    sealed=sets(tag,step=5)[0]
    used=sealed[4]
    old=clean[4]
    conflict=mark(tag,'other',True)
    other=mark('FFFF0000' if tag!='FFFF0000' else '0000FFFF')
    assert used!=conflict and used[656:696]==conflict[656:696]
    for label,base,point in (
        ('lost-review',clean,used),('stale-work',short,used),('stale-mark',sealed,old),
        ('other-history',sealed,conflict),('missing',clean,None),
        ('wrong-label',clean,other),('bad-marker',clean,bytes(512)+old[512:]),
        ('torn',sealed,used[:781]+bytes(SIZE-781)),
        ('extra',clean,old[:1024]+used[512:1024]+old[1536:]),
        ('blank',clean,bytes(SIZE))):
        yield label,base[:4]+(point,),SERIAL
    yield 'wrong-serial',clean,'AXIOM92-FAKE-0000001'
    yield 'read-failure',clean,'read-failure'


def changes(tag):
    base,s=sets(tag)
    partial=sets(tag,step=3)[0]
    yield 'change-review',1,base,s,mark(tag,C,True)
    yield 'change-repair',2,partial,s,mark(tag,'other',True)
    yield 'change-dispatch',0,sets(tag,k=0)[0],bytes(168),mark(tag,C,True)
