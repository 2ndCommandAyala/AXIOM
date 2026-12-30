"""Inspect both observed inputs and the kernel's private grant counters."""
from struct import unpack, pack

# Last denial class. A valid offer survives a rejected duplicate; neither
# a valid offer nor an active handle is inherited by the recipient.
reasons={'REVERSE':1,'HANDLE':2,'WIDE_HANDLE':2,'REVOKED':3,'EXPIRED':4,
         'REPEAT':5,'REPLAY':5,'FLOOD':5,'DEST':6,'WIDE_DEST':6,
         'INVALID':7,'WIDE':7}
accepted={None,'SMALL','REVERSE','REPEAT','REPLAY'}
never_offered={'SILENT','HANDLE','WIDE_HANDLE','REVOKED','EXPIRED','DEST',
               'WIDE_DEST','INVALID','WIDE'}
blocked_after_offer={'LATE_REVOKE','LATE_EXPIRE','CHANGED_ROUTE','BAD_SP',
                     'TRAP','MISMATCH','OVERRUN','FLOOD'}
cases=sorted(accepted|never_offered|blocked_after_offer,key=lambda x:x or '')
assert len(cases)==22

def check_mail(kind,lines,field,mem):
    assert len(lines)==8 and lines[-1]=='KERNEL READY64',lines
    assert field('RSP')==0x20000 and field('CR0')&8
    assert mem(0x100000,8)==pack('<Q',0x4158494f4d363421)
    assert mem(0x100200,1)==b'\x01'
    offered=int(kind not in never_offered)
    delivered=int(kind in accepted)
    payload=34 if kind=='SMALL' else 68
    wanted=payload if delivered else 21
    assert mem(0x100204,4)==pack('<I',wanted)
    audit=unpack('<14Q',mem(0x100400,112))
    owner,target,epoch,active,spent,pending,calls,offers,denials,why,commits,value,stamp,unused=audit
    assert (owner,target,epoch)==(0,3 if kind=='CHANGED_ROUTE' else 2,1)
    assert stamp==(3 if kind in ('EXPIRED','LATE_EXPIRE') else 2)
    assert (active,spent,pending,offers,commits,value)==(0,offered,0,offered,delivered,wanted),audit
    assert why==reasons.get(kind,0) and calls==offers+denials,audit
    if kind=='FLOOD':
        assert denials>1,audit
    else:
        assert calls==(0 if kind=='SILENT' else 2 if kind in ('REPEAT','REPLAY','REVERSE') else 1)
    assert lines[5]==f'IPC {"DELIVER" if delivered else "DEFAULT"} INPUT={wanted:016X}'
    gates=mem(0xa000,41*16)
    assert [i for i in range(41) if gates[16*i+5]&0x60]==[32,33]
    assert gates[34*16:40*16]==bytes(6*16) and gates[40*16+5]==0x8e
    first=('ACCEPT',32,payload)
    if kind in ('FLOOD','OVERRUN'): first=('TIMEOUT',40,0)
    elif kind=='TRAP': first=('DENIED',6,0)
    elif kind=='BAD_SP': first=('REJECT',32,payload)
    elif kind=='MISMATCH': first=('REJECT',32,payload+1)
    for i,(state,vector,result) in enumerate([first,('ACCEPT',32,2*wanted)]):
        assert lines[4+2*i]==f'USER {state} VECTOR={vector:016X} ERROR={0:016X}',lines
        frame=unpack('<16Q',mem(0x100300+i*128,128))
        v,err,ip,cs,flags,sp,ss,actual,code,stack,cr2,saved,used,page,r15,low=frame
        assert (v,err,actual)==(vector,0,result),frame
        assert (cs,ss,flags&0x3200)==(0x33,0x3b,0x200)
        assert (0x110000<=ip<0x111000) and sp==(0x112ff8 if kind=='BAD_SP' and i==0 else 0x113000)
        assert saved==(0x20000 if vector in (32,40) else 0x1d000)-56
        assert code==0x110005 and stack==(1<<63)|0x112007
        assert used==code|0x20 and page==stack|0x60
        if i==0:
            assert r15==low==0x6255444745543036
        else:
            assert r15==0x600d and low==wanted,frame
            assert unpack('<7Q',mem(saved,56))==frame[:7]
    assert mem(0x110000,4096)==bytes(4096) and mem(0x112000,4096)==bytes(4096)
