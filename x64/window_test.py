"""Shadow only. A proposal is a complete permutation, never a write or grant."""
from hashlib import sha256
import json
from pathlib import Path
from struct import pack,unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory
from lisp_test import boot,B,tree,emit
sys.path.insert(0,str(Path('workflows/window').resolve()))
from score import ROOT,RULES,ORDERS,evaluate,samples,summarize,qualifies

IMAGE=Path('build/window.img')
DISK=IMAGE.read_bytes()
SRC={k:(ROOT/(k+'.lisp')).read_bytes() for k in RULES}
assert bytes(j for p in ORDERS for j in p) in DISK
assert not any(s in DISK for s in [SRC['protected'],emit(tree(SRC['protected']))])
assert DISK[0x2400:0x3400]==Path('build/bootstrap.dat').read_bytes()
VM=b'USER VM VECTOR=0000000000000020 ERROR=0000000000000000'


def row(jobs):
    return bytes(v for pair in jobs for v in pair)


def packet(src,queues,tag):
    body=b'AX42'+pack('<HHH',len(src),len(queues),tag)+src+b''.join(map(row,queues))
    return body+bytes([sum(body)%256,10])


def record(code):
    return (pack('<H',len(code))+code).ljust(656,b'\0')


def validate(reply,rule,queues,tag):
    # Independently compute required results. No fallback order fabricated
    # from an invalid reply may count as a passed trial.
    lines,ram,info=reply
    src=SRC[rule]
    n=len(queues)
    assert 1<=n<=64 and len(lines)==11+2*n and len(ram)==8192 and len(info)==1088
    assert lines[0]==b'AXIOM 42 / BIOS' and lines[-1]==b'KERNEL READY64'
    assert lines[4:10]==[VM]*3+[b'B1=B2=B3 PROGRAM?']+[VM]*2
    assert ram[:3328]==(record(emit(tree(B)))*3+record(emit(tree(src)))*2).ljust(3328,b'\0')
    assert ram[4096:5120]==bytes(1024)
    assert ram[5120:]==packet(src,queues,tag)[:-2].ljust(3072,b'\0')
    assert unpack_from('<I',info,48)==(n,)
    assert not any(info[64+n*16:])
    orders=[]
    for j,jobs in enumerate(queues):
        log=info[64+16*j:80+16*j]
        assert lines[10+2*j]==VM
        assert lines[11+2*j]==b'ORDER '+log[8:][::-1].hex().upper().encode()
        assert log[:8]==row(jobs) and log[9:]==pack('<BHBBBB',j,tag,32,51,0,0)
        idx=log[8]
        assert idx<len(ORDERS) and sorted(ORDERS[idx])==[0,1,2,3]
        assert idx==(0 if rule=='arrival' else evaluate(jobs)[0]),('wrong rule result',j,idx)
        orders.append(idx)
    for j in range(6):
        v,err,ip,cs,flags,sp,ss,val=unpack_from('<8Q',ram,3328+128*j)
        assert (v,err,cs,sp,ss)==(32,0,51,0x113000,59) and 0x110000<=ip<0x111000
        assert flags&0x3200==0x200
        assert val==([len(emit(tree(B)))]*3+[len(emit(tree(src)))]*2+[2**32+orders[-1]])[j]
    return orders


def decide(reply,rule,queues,tag):
    try:
        return True,validate(reply,rule,queues,tag)
    except (AssertionError,ValueError,IndexError,TypeError,OverflowError):
        return False,[0]*len(queues)


def guest(src,queues,tag,kind=None,raw=None):
    image=DISK
    if kind:
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'probe.img'
            subprocess.run(['nasm','-DUSER_TASK=1','-DTIMER_TASK=1','-DOBS_TASK=1',
                '-DLISP_LAB=1','-DWINDOW_LAB=1','-DTEST_WINDOW_'+kind+'=1',
                '-f','bin','-Werror','-w-reloc-abs-word','-o',path,'x64/boot.asm'],check=True)
            image=path.read_bytes()
    return boot(raw if raw is not None else packet(src,queues,tag),image,window=True)


def controls():
    queues=[q for q,bits in samples(4201,'A',64)]
    tag=42
    for rule in RULES:
        reply=guest(SRC[rule],queues,tag)
        ok,orders=decide(reply,rule,queues,tag)
        assert ok,reply[0][-5:]
    assert any(orders)
    src=SRC['protected']
    def refused(r):
        assert decide(r,'protected',queues,tag)==(False,[0]*64)
    lines,ram,info=reply
    for altered in [None,([],ram,info),(lines[:-1],ram,info),
                    (lines[:11]+[lines[13]]+lines[12:],ram,info),
                    (lines[:11]+[lines[13],VM,lines[11]]+lines[14:],ram,info),
                    (lines,ram,info[:80]+info[64:80]+info[96:])]:
        refused(altered)
    assert not decide(reply,'protected',queues,tag+1)[0]
    assert not decide(reply,'protected',queues[::-1],tag)[0]
    assert not decide(reply,'arrival',queues,tag)[0]
    # A well-formed but incorrect answer in the middle, consistent on
    # both channels. Ensure that the external numerical check is decisive.
    j=next(k for k,i in enumerate(orders[:-1]) if i)
    data=bytearray(info)
    data[72+16*j]=0
    forged=lines.copy()
    forged[11+2*j]=b'ORDER '+data[72+16*j:80+16*j][::-1].hex().upper().encode()
    try:
        validate((forged,ram,data),'protected',queues,tag)
    except AssertionError as exc:
        assert exc.args[0][0]=='wrong rule result'
    else:
        raise AssertionError('suboptimal output accepted')
    refused((forged,ram,data))
    for kind,vector in [('SPIN',40),('FAULT',6),('WRONG',32)]:
        bad=guest(src,queues,tag,kind)
        assert unpack_from('<Q',bad[1],3328+128*5)[0]==vector
        assert bad[0][-1]==(b'KERNEL READY64' if kind=='WRONG' else b'HALT TASK')
        refused(bad)
    for code in (b'(+ x)',b'(f 1)',b'24'):
        bad=guest(code,queues,tag)
        assert bad[0][-1]==b'HALT TASK' and not any(bad[2][64:])
        refused(bad)
    valid=packet(src,queues,tag)
    damaged=[b'X'+valid[1:],valid[:-2]+bytes([valid[-2]^1,10]),valid[:-1]+b'.',
             packet(src,[],tag),packet(src,queues+[queues[0]],tag)]
    for job in ((0,1),(9,1),(1,0),(1,21)):
        damaged.append(packet(src,queues[:-1]+[queues[-1][:-1]+(job,)],tag))
    for raw in damaged:
        bad=guest(src,queues,tag,raw=raw)
        assert bad[0][-1]==b'HALT TASK' and not any(bad[2][64:])
        refused(bad)
    print('17 control boots + 10 negative consumer checks passed',flush=True)


def trial():
    seeds=json.loads((ROOT/'seeds.json').read_text())
    assert set(seeds)=={'A','B'} and seeds['A']!=seeds['B']
    both={}
    for case in ('A','B'):
        seed=seeds[case]
        assert 0<seed<2**64 and seed!=4201
        cases=list(samples(seed,case))
        records=[]
        for start in range(0,512,64):
            group=cases[start:start+64]
            queues=[q for q,b in group]
            picks=[]
            for rule in RULES:
                tag=1000*(1+(case=='B'))+start+len(picks)
                reply=guest(SRC[rule],queues,tag)
                ok,choices=decide(reply,rule,queues,tag)
                if not ok:
                    raise RuntimeError(('batch refused; retain arrival',case,start,rule,reply[0][-3:]))
                picks.append(choices)
            records.extend((jobs,bits,a,p) for (jobs,bits),a,p in zip(group,*picks,strict=True))
            print(case,len(records),'checked',flush=True)
        stats=summarize(records)
        data=b''.join(json.dumps(rec,separators=(',',':')).encode()+b'\n' for rec in records)
        Path('build/window-'+case+'.jsonl').write_bytes(data)
        both[case]=dict(stats=stats,passed=qualifies(stats),digest=sha256(data).hexdigest())
        print(case,both[case],flush=True)
    Path('build/window-result.json').write_text(json.dumps(both,sort_keys=True,indent=2)+'\n')


if __name__=='__main__':
    assert sys.argv[1:] in (['--check'],['--trial'])
    print(sha256(DISK).hexdigest(),flush=True)
    if sys.argv[1]=='--check':
        controls()
    else:
        trial()
    assert IMAGE.read_bytes()==DISK
