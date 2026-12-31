"""Replace journal programs and sealed comparison only. Recompute all menu CRCs."""
from pathlib import Path
from hashlib import sha256
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from pack98 import table,crc,B

assert __debug__
def build(name):
    old=(B/'history98.img').read_bytes()
    assert sha256(old).hexdigest()=='4674bfbfd1cacf8fc2edf73df8d5b6ae9416154da81b3501563f11d883e6fb09'
    disk=bytearray(old)
    if name=='source':
        review=(B/'compare99.img').read_bytes()
        assert len(review)==len(old)==1474560
        for i in range(6):
            a=(36+72*i)*512
            if i==4:
                for offset in (2,18):
                    buf=review[offset*512:offset*512+8192]
                    if offset==2:
                        tag=b'           SEED 83'
                        assert buf.count(tag)==1
                        buf=buf.replace(tag,b'  SHIFT 2  SEED 98')
                    else:
                        question=b'Accept this complete set locally? Y confirms. Esc cancels.'
                        assert buf.count(question)==1 and buf.count(b'Source by grant: ')==1
                        buf=buf.replace(question,b'Reserve then accept locally? Y confirms. Esc cancels.'.ljust(len(question),b'\0'))
                    disk[a+512*offset:a+512*offset+8192]=buf
            pos=a+1024
            span=disk[pos:pos+8192]
            assert span.count(b'SEED 98')==1
            disk[pos:pos+8192]=span.replace(b'SEED 98',b'SEED 99')
            role=('first' if i<3 else 'next')+('WORK','REVIEW','REPAIR')[i%3]
            install(disk,i,role)
    else:
        assert name in [w+'Cut'+str(k) for w,n in [('work',4),('review',5)] for k in range(1,n+1)]
        old=(B/'source99.img').read_bytes()
        disk=bytearray(old)
        install(disk,3 if name.startswith('work') else 4,name)
    menu=old[512:4608]
    assert menu.count(table(old))==1 and old[:512].count(crc(menu))==1
    new=menu.replace(table(old),table(disk)).replace(b'SEED 98',b'SEED 99')
    disk[:4608]=old[:512].replace(crc(menu),crc(new)).replace(b'AXIOM 98:',b'AXIOM 99:')+new
    assert len(disk)==1474560 and disk.count(b'SEED 99')==7 and new.count(table(disk))==1
    for file in ('gate79.bin','learned89.bin','rule89.bin','prefix88.bin','fit90.dat'):
        raw=(B/file).read_bytes()
        assert disk.count(raw)==old.count(raw)>0
    (B/(name+'99.img')).write_bytes(disk)

def install(disk,i,role):
    raw=(B/(role+'99.bin')).read_bytes()
    assert 0<len(raw)<=6144
    off=(72+72*i)*512
    disk[off:off+6144]=raw.ljust(6144,bytes(1))

if __name__=='__main__':
    name,=sys.argv[1:]
    build(name)
