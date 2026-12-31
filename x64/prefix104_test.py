"""Compare the three original reader bodies with an independent prefix oracle."""
from hashlib import sha256
from pathlib import Path
from itertools import product
from collections import Counter
import subprocess, sys
from tempfile import TemporaryDirectory
sys.path.insert(0,'x64')
from link103_test import volume,v,FULL

def read(name,expected):
    data=Path('x64',name).read_bytes()
    assert sha256(data).hexdigest()==expected
    return data.decode()
cycle=read('cycle74.h','6491872d3dfa036f3abec30776166d9019b72dfebe73091bf72ac542699697b4')
incident=read('fresh72.h','1ffc82a27173cb38a66370b68b8ff4f12fa495164d6a915aa827a82b5e000e11')
box=read('peer103.h','b63e6edcc0c98cd20abbda00a8cd7a339587be62d5ad8677a9c02059a2355a45')
base=read('fresh72_host.c','2b8b876a71ba13382c235a6b0ef91428816e2f9ef3b5209b9ccdf632143c6e70')
src=base.split('static int read_sector(')[0]
src=src.replace('records[2][48]','records[3][25]').replace('used[2]','used[3]')
src+="""
#define SHIFT76
#define CYCLE74
#define UNIQUE73
static byte label[8];
static int read_sector(unsigned unit,unsigned lba,int identify,byte *out)
{
    if (!unit || unit>3 || lba>(unit==3?144:48)) abort();
    unsigned j=unit-1;
    zero(out,512);
    if (identify) {
        if(lba) abort();
        const char *tag=j==0?"AXIOM76-BASE-0000001":j==1?"AXIOM76-KEEP-0000001":"AXIOM03-MAIL-0000001";
        for(unsigned i=0;i<20;++i) out[20+(i^1)]=tag[i];
        for(unsigned i=0;i<40;++i) out[54+(i^1)]=i<13?"QEMU HARDDISK"[i]:' ';
        out[121]=8;
    } else if (lba<=used[j]) copy(out,records[j][lba],512);
    return 1;
}
"""
src+=cycle.split('static void job74')[0]
raw=incident.split('static int append72')[0]
assert raw.count('#define LABEL76 ((byte *)0x1002a0)')==1
src+=raw.replace('#define LABEL76 ((byte *)0x1002a0)','#define LABEL76 label')
src+=box.split('static int bind76')[0]
src+="""
int main(void)
{
    if(fread(records,1,sizeof records,stdin)!=sizeof records || getchar()!=EOF) abort();
    for (used[0]=0;used[0]<=12;++used[0])
    for (used[1]=0;used[1]<=12;++used[1])
    for (used[2]=0;used[2]<=24;++used[2]) {
        Log72 h={0};
        Box76 b={0};
        zero(label,8);
        if (!scan72(&h,1)) { puts("gap"); continue; }
        if (!read76(&b,&h)) { puts("ahead"); continue; }
        printf("%u %u %u\\n",h.sectors,b.total,b.used);
    }
}
"""
with TemporaryDirectory() as tmp:
    dst=Path(tmp)
    (dst/'host.c').write_text(src)
    subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror','-O2','-Ix64',dst/'host.c','-o',dst/'host'],check=True)
    L=b'PLAN104X'
    raw=b''.join(b[:512*25] for b in (*v.pair(L,FULL),volume(L,24)))
    result=subprocess.run([dst/'host'],input=raw,check=True,stdout=subprocess.PIPE).stdout
    rows=result.decode().splitlines()
    assert len(rows)==4225
    totals=Counter()
    for (a,b,u),got in zip(product(range(13),range(13),range(25)),rows,strict=True):
        n=a+b
        count=(0,1,2,2,3,3,4)[n//4]
        expected='gap' if a-b not in (0,1) else 'ahead' if u>count*6 else f'{n} {count} {u}'
        assert expected==got,(a,b,u,expected,got)
        totals[got if got in ('gap','ahead') else 'pending' if n%4 else 'whole']+=1
    assert totals==dict(gap=3600,ahead=312,pending=216,whole=97)
    print(len(rows),dict(totals),sha256(result).hexdigest())
