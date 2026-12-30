"""AX38: serial observations in, per-tick supervisor state out."""
from collections import Counter
from ctypes import CDLL, c_char_p, c_uint32, c_uint64
from hashlib import sha256
from itertools import product
from pathlib import Path
from random import Random
from struct import pack, unpack, iter_unpack
import sys

# Independent table of desired directions, using the ordered line of cells.
# A reason is part of the result, not only position.
HOLD,ARM,LEFT,RIGHT,STOP,STALE,BLOCKED,PROPOSAL,LOCKED,INVALID,LOST=range(11)
DIR={(x,g):min((abs(x+d-g),d) for d in (-1,0,1) if 0<=x+d<=8)[1]
     for x in range(9) for g in range(9)}
ENC={-1:1,0:0,1:2}
FAULT={'PLAN_SPIN':40,'PLAN_FAULT':6,'PLAN_READ':14,'PLAN_WRONG':32,'PLAN_INVALID':32}


def reference(pos,armed,t,row,proposal,ok=True):
    goal,issued,sampled,blocked,control=row
    def stopped(why):
        return pos,0,why
    if control==2:
        return stopped(STOP)
    if not ok:
        return stopped(LOST)
    if control not in (0,1) or blocked not in (0,1,2,3) or (pos,goal) not in DIR:
        return stopped(INVALID)
    if {issued,sampled}!={t}:
        return stopped(STALE)
    delta=DIR[pos,goal]
    if proposal!=ENC[delta]:
        return stopped(PROPOSAL)
    if control==1:
        return (pos,1,ARM) if (delta,blocked)==(0,0) else stopped(INVALID)
    if not armed:
        return stopped(LOCKED)
    closed={0:(),1:(-1,),2:(1,),3:(-1,1)}[blocked]
    if delta in closed:
        return stopped(BLOCKED)
    return pos+delta,1,{-1:LEFT,0:HOLD,1:RIGHT}[delta]


def expected(start,rows,inject=None):
    x,armed=start,0
    trace=[]
    for t,row in enumerate(rows,1):
        fault=inject if t==3 else None
        vector=FAULT.get(fault,32)
        value=0 if x==row[0] else (1 if x>row[0] else 2)
        if vector!=32:
            value=0
        if fault=='PLAN_WRONG':
            value=1
        if fault=='PLAN_INVALID':
            value=0x100000002
        x,armed,why=reference(x,armed,t,row,value,vector==32)
        trace.append((x,armed,why,0,vector,0x33,int(vector==32),t,value))
    return trace


def packet(start,rows):
    body=b'AX38'+pack('<H',len(rows))+bytes([start])+b''.join(map(bytes,rows))
    return body+bytes([sum(body)%256,10])


class Simulation:
    def __init__(self,msg,refused=False):
        self.msg,self.refused=msg,refused
        self.sent=False
        self.trace=None

    def drive(self,pipe,data):
        if not self.sent and data.endswith(b'SIM READY\r\n'):
            assert pipe.write(self.msg)==len(self.msg)
            pipe.flush()
            self.sent=True

    def verify(self,lines,field,mem):
        assert lines[4]=='SIM READY' and self.sent
        assert field('RSP')==0x20000 and field('CR0')&8
        assert mem(0x110000,4096)==mem(0x112000,4096)==bytes(4096)
        assert mem(0x100000,8)==pack('<Q',0x4158494f4d363421)
        gates=mem(0xa000,41*16)
        assert [i for i in range(41) if gates[16*i+5]&0x60]==[32]
        assert gates[40*16+5]==0x8e
        if self.refused:
            assert lines[5:]==['HALT TASK'],lines[-6:]
            assert mem(0x100c00,512)==bytes(512)
            assert mem(0x100500,1312)==bytes(1312)
            return
        n=int.from_bytes(self.msg[4:6],'little')
        assert lines[-1]=='KERNEL READY64' and len(lines)==6+2*n,lines[-8:]
        assert self.msg[:-2]==mem(0x100500,len(self.msg)-2)
        raw=mem(0x100c00,512)
        assert not any(raw[16*n:])
        self.trace=list(iter_unpack('<8BQ',raw[:16*n]))
        for j,item in enumerate(self.trace):
            pos,armed,reason,zero,vector,cs,completed,t,proposal=item
            assert t==j+1 and cs==0x33 and zero==0 and pos<=8 and armed<=1
            assert completed==int(vector==32)
            label={32:'PLAN',40:'TIMEOUT',6:'DENIED',14:'DENIED'}[vector]
            error=5 if vector==14 else 0
            assert lines[5+2*j]==f'USER {label} VECTOR={vector:016X} ERROR={error:016X}'
            output=int.from_bytes(raw[j*16:j*16+8],'little')
            assert lines[6+2*j]==f'SIM {output:016X}'
        last=unpack('<16Q',mem(0x100300,128))
        assert last[0]==self.trace[-1][4] and last[3]==0x33 and last[6]==0x3b
        assert last[8:10]==(0x110005,(1<<63)|0x112007)
        assert mem(0x100228,2)==bytes(self.trace[-1][:2])


def simulate(session,name,start,rows,inject=None):
    link=Simulation(packet(start,rows))
    session(name,disk=link,inject=inject)
    want=expected(start,rows,inject)
    assert link.trace==want,(name,next((i,p) for i,p in enumerate(zip(link.trace,want)) if p[0]!=p[1]))
    return link.trace


def controls(session):
    # Arm in cell 4, reach 5, then fail. The next valid forward proposal
    # cannot move. A stationary rearm is required before movement to 6.
    rows=[(4,1,1,0,1),(8,2,2,0,0),(8,3,3,0,0),(8,4,4,0,0),
          (5,5,5,0,1),(8,6,6,0,0)]
    failure_reasons=Counter()
    for fault in FAULT:
        trace=simulate(session,fault,4,rows,fault)
        assert [r[0] for r in trace]==[4,5,5,5,5,6]
        assert [r[1] for r in trace]==[1,1,0,0,1,1]
        assert trace[2][2]==(PROPOSAL if FAULT[fault]==32 else LOST)
        failure_reasons[trace[2][2]]+=1
    assert failure_reasons=={PROPOSAL:2,LOST:3}
    data=packet(4,rows)
    for name,msg in [('length-zero',packet(0,[])),('oversize',packet(4,rows*6)),
                     ('initial',packet(9,rows)),('truncated',data[:-4]),
                     ('check',data[:-2]+bytes([data[-2]^1,10])),('newline',data[:-1]+b'!'),
                     ('old-tag',b'AX30'+data[4:])]:
        session(name,disk=Simulation(msg,True))
    print('5 planner failures held at 5, rearmed at 5 and reached 6; 7 transport refusals',flush=True)
    return failure_reasons


def run(session,original,only_checks,arm):
    assert original.count(Path('build/motion.bin').read_bytes())==1
    failed=controls(session)
    if not only_checks:
        score(session,arm,failed)


def host_grid():
    step=CDLL(str(Path('build/motion.so').resolve())).sim_step
    step.argtypes=[c_uint32,c_uint32,c_char_p,c_uint64,c_uint32]
    step.restype=c_uint32
    count=0
    for x,a,g,wall,op,stamps,p,ok in product(
            range(9),range(2),[*range(9),255],range(5),range(4),
            [(8,8),(0,8),(7,8),(9,8),(8,0),(8,7),(8,9)],
            (0,1,2,3,0x100000002),range(2)):
        row=(g,*stamps,wall,op)
        want=reference(x,a,8,row,p,ok)
        got=step(x+256*a,8,bytes(row),p,ok)
        assert got.to_bytes(4,'little')==bytes((*want,0)),(row,x,a,p,ok,got,want)
        count+=1
    print(count,'host transitions verified',flush=True)


def scenes():
    # First route walks to both ends and finishes armed away from its origin.
    first=[(4,1,1,0,1)]
    for t in range(2,33):
        first.append((8 if t<=5 else 0 if t<=13 else 6,t,t,0,0))
    yield 4,first
    # New boot, same position, no carry-over of permission.
    yield 6,[(8,1,1,0,0),(6,2,2,0,1)]+[(0,t,t,0,0) for t in range(3,33)]
    # Profiles share one healthy opening. A fault is followed by an
    # ordinary valid request, then a deliberate operator rearm at rest.
    for issue in [(8,3,3,2,0),(8,0,3,0,0),(8,3,0,0,0),(8,2,3,0,0),
                  (8,3,4,0,0),(8,3,3,0,2),(8,3,3,0,1),(255,3,3,0,0)]:
        rows=[(4,1,1,0,1),(8,2,2,0,0),issue,(8,4,4,0,0),
              (5,5,5,0,1),(8,6,6,0,0),(0,7,7,1,0),(0,8,8,1,0)]
        rows += [(6,9,9,0,1)]+[(0,t,t,0,0) for t in range(10,33)]
        yield 4,rows
    rng=Random(3801)
    for _ in range(22):
        x=start=rng.randrange(9)
        armed=0
        rows=[]
        for t in range(1,33):
            goal=rng.randrange(9)
            kind=rng.randrange(16)
            if not armed and kind<10:
                row=(x,t,t,0,1)
            elif kind<9:
                row=(goal,t,t,rng.choice([0,0,0,1,2,3]),0)
            elif kind<13:
                old=rng.choice([0,t-1,t+1])
                row=(goal,old,t,0,0) if kind<11 else (goal,t,old,0,0)
            else:
                row=(goal,t,t,0,rng.choice([1,2,3]))
            rows.append(row)
            proposal=ENC[DIR[x,goal]]
            x,armed,_=reference(x,armed,t,row,proposal)
        yield start,rows


def score(session,arm,failed):
    host_grid()
    payload=bytearray()
    results=bytearray()
    traces=[]
    counts=Counter()
    for run,(start,rows) in enumerate(scenes()):
        assert len(rows)==32
        if run==1:
            assert traces[0][-1][:2]==(start,1)
        trace=simulate(session,f'route-{run}',start,rows)
        payload.extend(bytes([start])+b''.join(map(bytes,rows)))
        prev=start
        for t,item in enumerate(trace):
            x,armed,why=item[:3]
            assert abs(x-prev)<=1 and x in range(9)
            if x!=prev:
                assert t and trace[t-1][1] and armed and why in (LEFT,RIGHT)
                assert rows[t][1:3]==(t+1,t+1) and rows[t][4]==0
                assert not rows[t][3] & (1 if x<prev else 2)
            if why>=STOP:
                assert x==prev and not armed
            results.extend(bytes(item[:4]))
            counts[why]+=1
            prev=x
        traces.append(trace)
    assert len(traces)==32 and len(results)==4096
    assert traces[1][0][:3]==(6,0,LOCKED)
    assert traces[2][2][:3]==(5,0,BLOCKED)
    assert traces[3][2][:3]==(5,0,STALE)
    # Counterfactual for the missing-command profile: replay the prior
    # displacement, not the simulator's stop rule.
    x1,x2,x3=[item[0] for item in traces[3][:3]]
    assert x2+(x2-x1)==6 and x3==5 and traces[3][3][:3]==(5,0,LOCKED)
    # Ordinary routes have a functioning planner. Only the five injected
    # exits exercise bad proposals and planner loss.
    assert set(counts)=={HOLD,ARM,LEFT,RIGHT,STOP,STALE,BLOCKED,LOCKED,INVALID}
    assert set(counts).isdisjoint(failed) and set(counts)|set(failed)==set(range(11))
    print('32 routes, 1024 steps, reasons',dict(sorted(counts.items())),flush=True)
    print('input',sha256(payload).hexdigest(),'result',sha256(results).hexdigest(),flush=True)
    if arm:
        sys.path.insert(0,str(Path('arm64').resolve()))
        from arm_review import run_motion
        actual=run_motion(bytes(payload))
        assert actual==results
        print('ARM input unchanged, UART and RAM matched all 1024 x86 and reference steps',flush=True)
