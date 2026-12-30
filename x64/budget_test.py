"""Checks independent of the text emitted by the guest's two-job dispatcher."""
from struct import unpack, pack

timeout=('TIMEOUT',40,0,0)
complete=('ACCEPT 42',32,0,42)
first_ok=('ACCEPT 68',32,0,68)
invalid=('DENIED',6,0,0)
scenarios={
    None:(timeout,complete),
    'FIRST_OK':(first_ok,complete),
    'BAD':(('REJECT',32,0,102),complete),
    'FIRST_FAULT':(invalid,complete),
    'CLI':(('DENIED',13,0,0),complete),
    'SPOOF':(('DENIED',13,322,0),complete),
    'FPU':(('DENIED',7,0,0),complete),
    'PENDING':(first_ok,complete),
    'BOTH':(timeout,timeout),
    'SECOND_FAULT':(timeout,invalid),
    'DIRTY_REGISTER':(timeout,invalid),
    'DIRTY_STACK':(timeout,invalid),
}

def check_pair(kind,lines,field,mem,expected_pair=None):
    assert lines[-1]=='KERNEL READY64' and len(lines)==7,lines
    assert field('RSP')==0x20000 and field('CR0')&8
    assert mem(0x100000,8)==pack('<Q',0x4158494f4d363421)
    assert mem(0x100200,1)==b'\1'
    assert mem(0x100204,4)==pack('<I',21)
    assert mem(0x100208,1)==bytes([int(kind=='PENDING')])
    gates=mem(0xa000,41*16)
    assert [i for i in range(41) if gates[16*i+5]&0x60]==[32]
    assert gates[33*16:40*16]==bytes(7*16)
    assert gates[40*16+5]==0x8e
    for i,(outcome,vector,error,result) in enumerate(scenarios[kind] if expected_pair is None else expected_pair):
        assert lines[4+i]==f'USER {outcome} VECTOR={vector:016X} ERROR={error:016X}',lines
        frame=unpack('<16Q',mem(0x100300+i*128,128))
        v,err,ip,cs,flags,sp,ss,value,code,stack,cr2,saved,used,used_stack,r15,low=frame
        assert (v,err,value)==(vector,error,result),frame
        assert cs==0x33 and ss==0x3b and flags&0x3200==0x200
        assert sp==0x113000 and 0x110000<=ip<0x111000
        assert saved==(0x20000 if vector in (32,40) else 0x1d000)-56
        assert code==0x110005 and stack==(1<<63)|0x112007
        assert used==code|0x20
        if i==0:
            assert r15==low==0x6255444745543036
            assert used_stack==stack|0x60
        else:
            expected=0 if kind in ('DIRTY_REGISTER','DIRTY_STACK') else 0x600d
            assert r15==expected and low==0
            assert unpack('<7Q',mem(saved,56))==frame[:7]
            if kind!='DIRTY_REGISTER':
                assert used_stack&0x20
    assert mem(0x110000,4096)==bytes(4096) and mem(0x112000,4096)==bytes(4096)
