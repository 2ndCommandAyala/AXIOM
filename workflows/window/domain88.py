"""Compare the exact guest code against independently sequenced FIFO work."""
import ctypes as C
from pathlib import Path
from tempfile import TemporaryDirectory
from collections import Counter
from hashlib import sha256
import subprocess,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from draw87 import populations
from domain81 import simulation

assert __debug__
PIN='ef030fe67615903d1f148a850de9c6c9c78e85921b388149362cf21469d6bd61'


def exercise(check):
    assert check(None,2,1,1)==11
    good=bytes(8)+bytes([1])+bytes(7)
    for n,x,y in ((0,1,1),(1,1,1),(11,1,1),(2,0,1),(2,9,1),(2,1,0),(2,1,9)):
        assert check(good,n,x,y)==11
    for bad in (bytes(16),bytes([1])*16,bytes([2])+good[1:],good[:1]+bytes([100])+good[2:],
                good[:2]+bytes([4])+good[3:],good[:10]+bytes([255])+good[11:]):
        assert check(bad,2,1,1)==11
    # An invalid later signal may not be masked by the first critical veto.
    assert check(b'\x00\x00\x02'+bytes(5)+b'\x01\x00\x04'+bytes(5),2,4,1)==11
    full,asked=populations()
    chosen=set(asked)
    stats=Counter()
    for row,text in full:
        jobs=tuple('AB'.index(c) for c in text)
        x,y=map(int,row[2:])
        n=len(jobs)
        # Absolute release positions from a FIFO simulation with deadline 0.
        ab,ba=[simulation(jobs,k,[0,0])[0] for k in (0,1)]
        later=[i for i in range(n) if ba[i]>ab[i]]
        fail=next((i+1 for i in later if ba[i]>(x,y)[jobs[i]]),0)
        buf=bytearray(b''.join(bytes([j,99,0])+b'\xff'*5 for j in jobs))
        for sig in (0,1,3):
            buf[2::8]=bytes([sig])*n
            assert check(bytes(buf),n,x,y)==fail
        stats['shapes']+=1
        if (row,text) not in chosen:continue
        for mask in range(1<<n):
            for i in range(n):
                buf[2+8*i]=2 if mask>>i&1 else (0,1,3)[i%3]
            first=next((i+1 for i in later if mask>>i&1 or ba[i]>(x,y)[jobs[i]]),0)
            assert check(bytes(buf),n,x,y)==first,(row,text,mask,first)
            stats['masks']+=1
            if fail:
                stats['old_veto']+=1
                if first<fail:stats['earlier_veto']+=1
            else:
                stats['added' if first else 'keep']+=1
                if any(ab[i]>max(ba[i],(x,y)[jobs[i]]) for i in range(n)):
                    stats['gain_declined' if first else 'gain_kept']+=1
    keys=('shapes','masks','old_veto','added','keep','gain_declined','gain_kept')
    assert [stats[k] for k in keys]==[127360,874952,295088,282666,297198,198984,264004]
    print(dict(sorted(stats.items())))


def main():
    image=Path('build/critical88.img').read_bytes()
    assert sha256(image).hexdigest()==PIN
    with TemporaryDirectory() as d:
        so=Path(d)/'guard.so'
        raw=Path(d)/'guard.bin'
        subprocess.run(['cc','-nostdlib','-shared','build/prefix88.o','-o',so],check=True)
        subprocess.run(['objcopy','-O','binary','-j','.text',so,raw],check=True)
        b=raw.read_bytes()
        assert b==Path('build/prefix88.bin').read_bytes() and image.count(b)==6
        for i in (1,3,5):
            for k in (18,36):
                off=512*(36*i+k)
                assert image[off:off+8192].count(b)==1
        check=C.CDLL(str(so)).prefix81
        check.argtypes=(C.c_char_p,C.c_uint,C.c_uint,C.c_uint)
        check.restype=C.c_uint
        exercise(check)


if __name__=='__main__': main()
