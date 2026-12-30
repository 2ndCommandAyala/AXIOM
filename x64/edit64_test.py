"""Keyboard-only edit trial. Only disposable, newly created regular files."""
from contextlib import contextmanager
from dataclasses import replace
from functools import lru_cache
from hashlib import sha256
from itertools import permutations
from pathlib import Path
from struct import pack
from tempfile import TemporaryDirectory
from time import monotonic,sleep
import os,subprocess,sys

import workspace_test as w

assert __debug__
IMAGE=Path('build/edit64.img').read_bytes()
IDS=tuple(f'AXIOM64-EDIT-{n:07d}' for n in (1,2))
N=0
ZERO=bytes(512)


def opened(x):
    return replace(x,rows=tuple((i,t,1,n) for i,t,_,n in x.rows))


def done(x,i):
    assert 0<=i<4 and x.rows[i][2] and x.rev<65535
    a=list(x.rows)
    id_,t,_,text=a[i]
    a[i]=(id_,t,0,text)
    return replace(x,rows=tuple(a),rev=x.rev+1)


def drive(x):
    mark=(IDS[x.desk-1]+' DISPOSABLE QEMU ONLY 64').encode()
    return mark.ljust(512,b'\0')+x.disk()[512:1536]+ZERO*8+bytes([0xb0+x.desk])*(1048576-11*512)


def show(pair,model,index,partial=False):
    i=model.desk-1
    disk=pair[i]
    pos=(3+index*2)*512
    assert 0<=index<4 and disk[pos+512:pos+1024]==ZERO
    record=model.disk()[512:1536]
    assert disk[pos:pos+512] in (ZERO,record[:512])
    if partial:
        record=record[:512]
    data=list(pair)
    data[i]=disk[:pos]+record+disk[pos+len(record):]
    return tuple(data)


BASE=(drive(w.A),drive(w.B))


class Disks:
    def attach(self,root,args):
        self.paths=[]
        assert args[args.index('-serial')+1]==args[args.index('-nic')+1]=='none'
        for i,(body,serial) in enumerate(zip(self.pair,self.ids,strict=True)):
            assert i in (0,1) and serial in IDS+w.SERIAL
            if body is None:
                self.paths.append(None)
                continue
            p=root/f'desk{i}.raw'
            with p.open('xb') as stream:
                stream.write(body)
            assert p.is_file() and not p.is_symlink()
            self.paths.append(p)
            args.extend(['-drive',f'file={p},format=raw,if=none,id=j{i},cache=writethrough',
                         '-device',f'ide-hd,drive=j{i},bus=ide.0,unit={i},serial={serial}'])


@lru_cache(None)
def fixture(flag):
    assert flag in ['TEST64_'+case+'='+v for case in ('VERIFY','CUT') for v in '12']
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        cflags=next(z.split('=',1)[1].split() for z in Path('Makefile').read_text().splitlines()
                    if z.startswith('RECEIPT_CFLAGS '))
        more=['-fno-pie','-fno-asynchronous-unwind-tables','-fcf-protection=none',
              '-mgeneral-regs-only','-mno-red-zone']
        subprocess.run(['cc',*cflags,*more,'-DEDIT64','-D'+flag,'-c','x64/workspace.c',
                        '-o',root/'variant.o'],check=True)
        subprocess.run(['ld','-T','x64/reconcile.ld','-o',root/'variant.elf',
                       root/'variant.o','build/edit64-view.o'],check=True)
        subprocess.run(['objcopy','-O','binary','-j','.text',root/'variant.elf',root/'variant.bin'],check=True)
        code=(root/'variant.bin').read_bytes()
        assert 0<len(code)<=8192 and IMAGE[0x2400:0x4400]==Path('build/edit64.bin').read_bytes().ljust(8192,b'\0')
        return IMAGE[:0x2400]+code.ljust(8192,b'\0')+IMAGE[0x4400:]


def check(g,title,d=None):
    g.wait(lambda r:r[5].startswith(title) and (('HLT=1' in w.regs(g)) if title=='STOPPED'
                    else g.read(w.STATE,4)==pack('<I',1)))
    r=g.screen()
    assert r[1].endswith('SEED 64') and r[5].startswith(title),r
    if d:
        assert r[7].startswith(w.NAMES[d-1]),r
    return r


def stats(g):
    return {int(x['device'][1]):(x['stats']['rd_bytes'],x['stats']['wr_operations'],
               x['stats']['wr_bytes']) for x in g.call('query-blockstats')
               if x.get('device','').startswith('j')}


@contextmanager
def run(pair=BASE,flag=None,ids=IDS,*,cut_review=False):
    global N
    d=Disks()
    d.pair,d.ids=pair,ids
    with w.boot(IMAGE if flag is None else fixture(flag),scratch_disk=d) as g:
        g.snap=lambda:tuple(p.read_bytes() if p else None for p in d.paths)
        g.paths64=d.paths
        end=monotonic()+32
        while g.read(w.STATE,4)!=pack('<I',1):
            assert monotonic()<end,g.screen()
            sleep(.04)
        check(g,'LOCKED')
        w.cleared(g)
        assert g.snap()==pair
        assert set(stats(g))=={i for i,p in enumerate(pair) if p is not None}
        assert all(s[1:]==(0,0) for s in stats(g).values())
        yield g
        if cut_review:
            # Shutdown with a preview deliberately open. It has not
            # reached the ordinary idle cleanup path.
            check(g,'REVIEW',1)
            pending(g,w.A)
            assert g.snap()==pair and all(v[1:]==(0,0) for v in stats(g).values())
        else:
            w.cleared(g)
    N+=1


def unchanged(g,pair,before,d,ops=0):
    now=stats(g)
    for i in now:
        if i!=d-1:
            assert now[i]==before[i],(now,before)
        else:
            assert tuple(a-b for a,b in zip(now[i][1:],before[i][1:]))==(ops,512*ops),(now,before)
    assert g.snap()==pair
    w.cleared(g)


def begin(g,d,key):
    g.key(str(d))
    check(g,'SELECTED',d)
    g.key(key)
    check(g,'CONFIRM',d)
    g.key('y')


def read(g,m,kind='n',tail=None):
    pair,before=g.snap(),stats(g)
    begin(g,m.desk,kind)
    if kind=='p' and tail is not None:
        r=check(g,'REFUSED')
        assert 'interrupted' in r[5]
    elif kind=='p':
        r=check(g,'PROPOSAL ONLY',m.desk)
        assert r[10].split()==(['Earliest','open','task','ID:',str(m.next())]
            if m.next() else ['No','open','tasks.'])
        assert g.read(0x100e01,1)==b'\3' and m.note not in str(r)
    else:
        r=check(g,'VIEW ONLY',m.desk)
        assert r[7].endswith(' '+str(m.rev)) and r[9]==m.note
        for row,(i,t,on,text) in zip(r[14:18],m.rows,strict=True):
            assert row.split()==[str(i),'OPEN' if on else 'DONE',str(t),*text.split()]
        if tail is not None:
            assert 'Unsealed' in r[19] and r[19].endswith(' '+str(m.rows[tail][0]))
        else:
            assert r[19]==''
    unchanged(g,pair,before,m.desk)
    return r


def pending(g,m):
    for a in (0x110000,0x112000,0x114000):
        assert g.read(a,4096)==bytes(4096)
    assert g.read(0x115000,4096)==m.disk()[512:1024]+bytes(3584)
    assert all(not e&4 for e in g.read(0x4000,4096)[::8])
    assert g.read(w.STATE+4,8)==bytes(8)


def preview(g,m,i,blocked=False,tail=False):
    pair,before=g.snap(),stats(g)
    begin(g,m.desk,'e')
    r=check(g,'EDIT',m.desk)
    assert r[7].endswith(' '+str(m.rev)),r
    pending(g,m)
    g.key('asdf'[i])
    if blocked:
        check(g,'REFUSED')
        unchanged(g,pair,before,m.desk)
        return
    r=check(g,'REVIEW',m.desk)
    assert r[9].endswith(' '+str(m.rows[i][0])) and r[10]==m.rows[i][3]
    assert r[12].split()==['Revision:',str(m.rev),'to',str(m.rev+1)]
    assert ('Resume' in r[14])==tail
    pending(g,m)
    assert g.snap()==pair and before[m.desk-1][1:]==stats(g)[m.desk-1][1:]


def commit(g,m,i,n,tail=False):
    pair,before=g.snap(),stats(g)
    new=done(m,i)
    preview(g,m,i,tail=tail)
    g.key('y')
    r=check(g,'SAVED',m.desk)
    assert r[9].endswith(' '+str(m.rows[i][0])) and r[11].endswith(' '+str(new.rev))
    unchanged(g,show(pair,new,n),before,m.desk,1 if tail else 2)
    return new


def demo():
    with run() as g:
        read(g,w.A,'p')
        next_a=commit(g,w.A,3,0)
        print('recorded',stats(g),g.screen()[11])
        pair=g.snap()
    with run(pair) as g:
        read(g,next_a)
        g.capture('edit64-saved')
        print('restarted',read(g,next_a,'p')[10])
        read(g,w.B)
        preview(g,next_a,3,blocked=True)


def orders(group):
    total=0
    for index,order in enumerate(permutations(range(4))):
        if index//4!=group:
            continue
        desks=[opened(w.A),opened(w.B)]
        with run(tuple(map(drive,desks))) as g:
            for n in range(4):
                for a in (0,1):
                    i=order[n] if not a else order[3-n]
                    desks[a]=commit(g,desks[a],i,n)
                    total+=1
            for m in desks:
                read(g,m)
                read(g,m,'p')
                preview(g,m,0,blocked=True)
            print('dual order',index,order)
    assert total==32


def make_group(i):
    def chunk(): orders(i)
    chunk.__name__='orders-'+str(i)
    return chunk


def history():
    order=(2,0,1,3)
    base=(drive(opened(w.A)),drive(opened(w.B)))
    def play(stop):
        pair=base
        tasks=[opened(w.A),opened(w.B)]
        if not stop:
            with run(base) as g:
                for k in range(4):
                    for i in range(2):
                        tasks[i]=commit(g,tasks[i],order[k],k)
                return g.snap()
        for k in range(4):
            for i in range(2):
                with run(pair) as g:
                    read(g,tasks[i])
                    tasks[i]=commit(g,tasks[i],order[k],k)
                    pair=g.snap()
        with run(pair) as g:
            for m in tasks:
                read(g,m)
                read(g,m,'p')
        return pair
    ref=play(False)
    recovered=play(True)
    assert ref==recovered
    print('identical final disks',*[sha256(d).hexdigest() for d in ref])


def cuts(d):
    x=opened(w.A if d==1 else w.B)
    start=(drive(opened(w.A)),drive(opened(w.B)))
    for case in ('CUT','VERIFY'):
        for stage in (1,2):
            # Exercise early and last writable slot. Only the requested
            # operation may affect the selected file; compare the full pair.
            n=0 if case=='CUT' else 3
            m=x
            pair=start
            for k in range(n):
                m=done(m,k)
                pair=show(pair,m,k)
            i=3
            changed=done(m,i)
            with run(pair,'TEST64_'+case+'='+str(stage)) as g:
                before=stats(g)
                preview(g,m,i)
                g.key('y')
                stop=check(g,'STOPPED')
                assert 'unconfirmed' in stop[5] and not any('SAVED' in row for row in stop)
                want=show(pair,changed,n,partial=stage==1)
                unchanged(g,want,before,d,stage)
                g.type('eyfy')
                assert g.screen()==stop and g.snap()==want
                saved=g.snap()
            with run(saved) as g:
                g.key('y')
                check(g,'LOCKED')
                assert g.snap()==saved
                if stage==1:
                    read(g,m,tail=i)
                    read(g,m,'p',tail=i)
                    if case=='CUT':
                        preview(g,m,1,blocked=True)
                    preview(g,m,i,tail=True)
                    if d==1 and n==0:
                        sleep(.07)
                        g.capture('edit64-pending')
                    g.key('esc')
                    check(g,'LOCKED')
                    assert g.snap()==saved
                    commit(g,m,i,n,tail=True)
                else:
                    preview(g,changed,i,blocked=True)
                assert g.snap()==show(pair,changed,n)
                read(g,changed)
                read(g,changed,'p')
            print('recovered',d,case,stage,'slot',n+1)


def atlas(): cuts(1)
def birch(): cuts(2)


def controls():
    with run(cut_review=True) as g:
        before=stats(g)
        g.type('eyfy')
        check(g,'LOCKED')
        preview(g,w.A,3)
        g.key('esc')
        check(g,'LOCKED')
        g.key('y')
        check(g,'LOCKED')
        preview(g,w.A,1,blocked=True)
        unchanged(g,BASE,before,1)
        preview(g,w.A,3)
    with run() as g:
        before=stats(g)
        g.key('y')
        check(g,'LOCKED')
        unchanged(g,BASE,before,1)
        preview(g,w.A,3)
        g.key('f10')
        check(g,'STOPPED')
        unchanged(g,BASE,before,1)
    for note,accepted in ((65534,True),(65535,False)):
        x=replace(w.A,rev=note)
        with run((drive(x),None)) as g:
            if accepted:
                x=commit(g,x,3,0)
                read(g,x)
            preview(g,x,0,blocked=True)
    with run((None,BASE[1])) as g:
        commit(g,w.B,0,0)
    with run(BASE) as g:
        read(g,w.A)
        commit(g,w.A,3,0)
    with run(BASE) as g:
        read(g,w.A)
        commit(g,w.A,3,0)
        print('negative: intact old volume allows repeated completion under fresh approval')


def bad_media():
    old=BASE[0]
    x=done(w.A,3)
    newer=show(BASE,x,0)[0]
    def splice(raw,pos,content):
        return raw[:pos]+content+raw[pos+len(content):]
    def record(m):
        return m.disk()[512:1536]
    bad=[('blank',bytes(1048576)),('absent',None),('size',old[:-512]),('marker',b'X'+old[1:]),
         ('other',BASE[1]),('seed63',w.BASE[0]),('seal missing base',splice(old,1024,ZERO)),
         ('wrong pad',splice(old,200,b'!')),('seal alone',splice(newer,1536,ZERO)),
         ('torn payload',splice(newer,1536+98,bytes(512-98))),
         ('torn seal',splice(newer,2048+480,bytes(32))),
         ('uncommitted gap',splice(old,5*512,record(x)[:512])),
         ('sealed gap',splice(old,5*512,record(x))),
         ('row after pending',splice(splice(newer,2048,ZERO),5*512,record(done(x,0)))),
         ('repeat generation',splice(newer,5*512,record(x))),
         ('reopening',splice(newer,5*512,record(replace(w.A,rev=9))))]
    for name,modified in [('note',replace(x,note='Different note.')),('role',replace(x,desk=2)),
                          ('revision gap',replace(x,rev=10)),('same status',replace(w.A,rev=8)),
                          ('two edits',replace(done(x,0),rev=8))]:
        bad.append((name,splice(old,1536,record(modified))))
    for name,media in bad+[('serial',old)]:
        ids=w.SERIAL if name=='serial' else IDS
        pair=media,BASE[1]
        with run(pair,ids=ids) as g:
            before=stats(g)
            for action in 'epn':
                begin(g,1,action)
                check(g,'REFUSED')
                unchanged(g,pair,before,1)
            print('blocked',name)


def changed():
    x=opened(w.A)
    fresh=drive(x),BASE[1]
    def history2(order):
        data=fresh
        m=x
        for index,i in enumerate(order):
            m=done(m,i)
            data=show(data,m,index)
        return m,data
    two,left=history2((0,1))
    same,right=history2((1,0))
    assert two==same and left!=right
    tests=[(left,two,right,'prior order'),
           (fresh,x,(drive(replace(x,note='New note.')),BASE[1]),'note'),
           (fresh,x,show(fresh,done(x,3),0,True),'payload'),
           (fresh,x,show(fresh,done(x,3),0),'commit'),
           (fresh,x,(drive(replace(x,rev=9)),BASE[1]),'revision'),
           (fresh,x,(w.BASE[0],BASE[1]),'old format')]
    for pair,m,swapped,why in tests:
        with run(pair) as g:
            before=stats(g)
            preview(g,m,3)
            # Only the harness-owned disposable file, after preview.
            with g.paths64[0].open('r+b') as f:
                f.write(swapped[0])
                f.flush()
                os.fsync(f.fileno())
            g.key('y')
            assert 'unconfirmed' in check(g,'STOPPED')[5]
            unchanged(g,swapped,before,1)
            print('changed before confirmation',why)


def suite(groups):
    for case in groups:
        start=N
        case()
        print(case.__name__,N-start,'boots passed')
    assert IMAGE==Path('build/edit64.img').read_bytes()
    print(N,sha256(IMAGE).hexdigest())


if __name__=='__main__':
    cases={f.__name__:f for f in (demo,atlas,birch,history,controls,bad_media,changed,*(make_group(i) for i in range(6)))}
    suite([cases[arg] for arg in sys.argv[1:]] or cases.values())
