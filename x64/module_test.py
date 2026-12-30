"""Check the independent source slot, its page lifetime and rule execution."""
from dataclasses import dataclass
from struct import unpack,pack_into
from pathlib import Path
from zlib import crc32
from source_module import OFFSET,PAGE,module,read_source,assemble
from order_test import RULE,check_order
from nested_test import run as mixed,run_values,Tree,shapes,label,numeric,render,DEFAULT
from dual_test import NONE

ALT=RULE.replace(b'(+ x 1)',b'(- (+ x 2) 1)')
READ=(1<<63)|0xf005


@dataclass(frozen=True)
class Change:
    source: bytes=RULE
    status: int=0
    tree: object=DEFAULT

    def image(self,original):
        original=Tree(self.tree).image(original)
        data=bytearray(original)
        data[OFFSET:OFFSET+PAGE]=module(self.source)
        assert data[:OFFSET]==original[:OFFSET] and data[OFFSET+PAGE:]==original[OFFSET+PAGE:]
        return data


@dataclass(frozen=True)
class Corrupt:
    kind: str

    def image(self,original):
        data=bytearray(original)
        page=data[OFFSET:OFFSET+PAGE]
        if self.kind=='missing':
            page=bytes(PAGE)
        elif self.kind=='native':
            page=data[0x4c00:0x5c00]
        elif self.kind=='payload':
            page[19]^=1
        elif self.kind=='checksum':
            page[8]^=1
        else:
            # Layout and byte policy must hold even with a matching CRC.
            if self.kind in ('empty','short','long','huge'):
                size={'empty':0,'short':235,'long':513,'huge':65535}[self.kind]
                pack_into('<H',page,14,size)
            else:
                i,c={'magic':(0,0),'role':(4,0),'flags':(12,1),'padding':(4095,1),
                     'nul':(16,0),'newline':(20,10),'nonascii':(17,255)}[self.kind]
                page[i]=c
            pack_into('<I',page,8,crc32(page[12:]))
        data[OFFSET:OFFSET+PAGE]=page
        return data


FAULTS={'MODULE_WRITE':(0x100b00,7),'MODULE_EXEC':(0x100b00,21),
        'MODULE_DIRECT':(0x100380,7),'MODULE_JUMP':(0x100380,21),
        'MODULE_VM':(0x100300,4),'MODULE_REUSE':(0x100100,4)}


def run(session,full,original):
    assert read_source()==RULE and original[OFFSET:OFFSET+PAGE]==module(RULE)
    assert RULE not in original[:OFFSET] and ALT not in original[:OFFSET]
    if full:
        mixed(session)
        run_values(session)
        return
    for source in (b'',b'x'*513,b'abc\0',b'\xff',b'x\ny'):
        try:module(source)
        except ValueError:continue
        raise AssertionError('invalid source packed')
    core=Path('build/module-core.raw').read_bytes()
    assert assemble(core,RULE)==original
    assert assemble(core,ALT)==Change(ALT).image(original)
    assert assemble(core,ALT)!=original
    session('reference')
    session('replacement',probe=Change(ALT))
    session('max',probe=Change(ALT.ljust(512)))
    session('restored',probe=Change())
    for n in (237,239,240,255,256,257,511,512):
        session(f'length-{n}',probe=Change(RULE.ljust(n)))
    for n in range(1,11):
        shape=next(t for t,k in shapes(4) if k==n)
        for make_tree in (numeric,label):
            tree=make_tree(shape,n)
            for i,rule in enumerate((RULE,ALT)):
                session(f'{make_tree.__name__}-{n}-{i}',probe=Change(rule,tree=tree))
    for name in ('missing','native','payload','checksum','empty','short','long','huge',
                 'magic','role','flags','padding','nul','newline','nonascii'):
        session(name,probe=Corrupt(name))
    session('short-read',inject='MODULE_SHORT')
    for name in FAULTS:
        session(name,inject=name)
    # An otherwise valid syntax tree can exceed the compiler export window.
    big=b'0'
    for _ in range(4):
        big=b'(if0 '+big+b' '+big+b' '+big+b')'
    assert len(big)<=512
    for name,b,status in [('syntax',b'(',2),('deep',b'(at '*13+b'x'+b')'*13,3),
                          ('literal',b'65536',4),('tokens',big,1),
                          ('wrong-rule',RULE.replace(b'b) 48)',b'b) 32)'),6)]:
        session(name,probe=Change(b,status))


def check_module(image,probe,kind,lines,field,mem):
    page=image[OFFSET:OFFSET+PAGE]
    if kind=='MODULE_SHORT':
        page=page[:-512]+bytes([0xa5])*512
    assert mem(0xf000,PAGE)==page,lines
    flags=unpack('<4Q',mem(0x100680,32))
    assert flags[0]==flags[3]==0,(lines,flags)
    assert mem(0x4000+15*8,8)==bytes(8)
    for addr in (0x110000,0x112000,0x114000,0x115000):
        assert mem(addr,PAGE)==bytes(PAGE)
    if isinstance(probe,Corrupt) or kind=='MODULE_SHORT':
        assert lines[4:]==['COMPONENTS 3 OK','HALT MODULE'],lines
        assert field('RSP')==0x20000 and flags==(0,)*4
        assert mem(0x100300,768)==bytes(768) and mem(0x100b00,768)==bytes(768)
        return
    if isinstance(probe,Tree) and probe.invalid is not None:
        assert flags==(0,)*4
    elif kind!='INPUT_COPY':
        assert tuple(f&~0x60 for f in flags)==(0,READ,READ,0),(lines,flags)
    if kind in FAULTS or (isinstance(probe,Change) and probe.status):
        late=kind=='MODULE_REUSE'
        msg='GENERATED INCOMPLETE' if late else 'GENERATED REFUSED'
        assert lines[-2:]==[msg,'KERNEL READY64'] and field('RSP')==0x20000,lines
        assert unpack('<QQ',mem(0x100600,16))==(5 if late else 2,NONE)
        assert mem(0x100500,256)==bytes(256)
        if not late:assert mem(0x100b80,640)==bytes(640)
        if kind in FAULTS:
            addr,err=FAULTS[kind]
            frame=unpack('<16Q',mem(addr,128))
            assert (frame[0],frame[1],frame[3],frame[10])==(14,err,0x33,0xf010),(kind,frame)
        elif probe.status==6:
            for addr in (0x100300,0x100380):
                assert unpack('<Q',mem(addr+56,8))[0]==6
            for addr in (0x100400,0x100480):
                assert unpack('<I',mem(addr,4))[0]==4
        else:
            assert unpack('<Q',mem(0x100b00+56,8))[0]==probe.status
            assert mem(0x100300,128)==bytes(128)
        return
    case=Tree(probe.tree) if isinstance(probe,Change) else probe
    check_order(image,case,kind,lines,field,mem,
                module_offset=OFFSET)
    if kind is None and (case is None or case.invalid is None):
        assert flags[1:3]==(READ|0x20,READ|0x20)
        changed=isinstance(probe,Change) and probe.source.startswith(ALT)
        # Count the arithmetic in the two rules independently. ALT uses
        # (- (+ x 2) 1) in place of (+ x 1): one more operation per byte.
        raw=render(case.tree if case else DEFAULT)
        cost={' ':3,'(':4,')':8,'*':8,'+':9,'-':10,'x':10}
        expected=sum(cost.get(ch,11)+int(changed) for ch in raw)
        for addr in (0x100370,0x1003f0):
            assert unpack('<I',mem(addr,4))[0]==expected,(raw,expected,changed)
