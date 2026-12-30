"""Host-only layout preflight. No disk I/O beyond reading three build files."""
from pathlib import Path
from hashlib import sha256

assert __debug__
SLOTS={
 'dispatch83':'e8da55c6a29887f31333710f5f5cf3c004b0f51b49f7c0cef82986a0d5eda946',
 'accept83':'6e213a810c378735f467cde94a422e433102fc2e8f2db0a2eb21e49edb3cf159',
 'mend84':'49374627d663de56d4e23f89f843d68f6cbbb4ca176e3058ee452f210fcee6fa',
}
# Each original boot sector reads three 16-sector spans. Keep 18-sector
# track alignment, two cylinders per role, first cylinder held for boot.
SPANS=(2,18,36)


def layout():
    disk=bytearray(1474560)
    for index,(name,pin) in enumerate(SLOTS.items()):
        source=Path('build',name+'.img').read_bytes()
        assert len(source)==len(disk) and sha256(source).hexdigest()==pin
        assert source[510:512]==b'\x55\xaa'
        base=(1+2*index)*36
        recovered=bytearray(len(disk))
        for start in SPANS:
            assert start%18+16<=18
            src=slice(512*start,512*(start+16))
            dst=slice(512*(base+start),512*(base+start+16))
            assert dst.stop<=len(disk) and not any(disk[dst])
            disk[dst]=source[src]
            recovered[src]=disk[dst]
        assert recovered[512:]==source[512:]
        print(name,'cylinders',base//36,base//36+1,'all payload bytes preserved')
    assert not any(disk[:36*512]) and not any(disk[7*36*512:])
    print('144 payload sectors; no boot selector installed or executed')


if __name__=='__main__':layout()
