"""No guest memory writes. Faults change only disposable media in separate machines."""
from time import sleep
from device98 import r,m,q,tag,select,pc,join,one,halt,change,PIN,quiet

assert __debug__
m.CASES.update(
    tie98=('1142','A00D B01F B02V A03D','w'),
    quiet98=('1141','A00V B00V',''),
    different98=('1141','A00D B00V',''),
    seq98=('1141','A01V B00V',''),
    order98=('1141','B00V A00V',''),
    due98=('1142','A00V B00V',''),
    count98=('1141','A00V B00V B01V',''),
    otherSize98=('1151','B00C B01V A09F',''),
    ten98=('4411','A00F B01F A02V B03V A04F B05F A06V B07V A08F B09F',''))
CASES=[('plain','renew'),('manual','plain'),('veto','veto'),('veto','manual'),
       ('tie-manual','tie-renew'),('quiet98','quiet98'),('ten98','ten98'),
       ('compat','other'),('quiet98','different98'),('quiet98','seq98'),
       ('quiet98','order98'),('quiet98','due98'),('quiet98','count98'),
       ('plain','otherSize98')]
BAD=['old-work','old-seal','second-work','second-seal','partial','replace-first','replace-second']
TITLE='Already accepted. C compares sealed shifts.'
MARK=('Shift 2: ','Different inputs.')


def sealed(t,kind):
    if kind in ('plain','renew','manual','tie-renew','tie-manual'):
        nm='tie98' if kind.startswith('tie-') else 'timing'
        return one(t,nm,kind!='plain',4 if nm=='tie98' else 3,2 if kind.endswith('manual') else 0,True)
    return m.sets(t,kind,step=5)


def comparison(g,state):
    saved=q.data(g)
    assert saved[0x23c]==6 and saved[0x211]==6 and not saved[0x391]
    g.key('c')
    z=g.wait(lambda rows:rows[3].startswith(MARK) and rows[3].endswith('.'))
    sleep(.04)
    z=g.screen()
    assert z[3].startswith(MARK)
    d=q.data(g)
    assert d[0x391]==46 and d[0x2a0:0x348]==state
    assert d[:0x391]+d[0x392:]==saved[:0x391]+saved[0x392:]
    assert not any(d[0x400:]) and not d[0x23d] and not r.u32(d,0x234)
    r.safe(g)
    r.media(g,g.bodies,g.total)
    return z


def stale(g,screen):
    for key in ('y','r','w','spc','ret'):
        g.key(key)
        sleep(.045)
        assert g.screen()==screen
    assert not r.u32(q.data(g),0x234)
    r.media(g,g.bodies,g.total)


def finish(g):
    g.key('f10')
    return halt(g,g.bodies,r.NONE,0)


def cold(t,a,b):
    first,_=sealed(t,a)
    nxt,state=sealed(t,b)
    body=join(first,nxt)
    with pc(t,body) as g:
        g.lane=1
        select(g,1,TITLE,state)
        original=g.screen()
        z=comparison(g,state)
        stale(g,z)
        g.key('c')
        sleep(.06)
        g.wait(lambda rows:rows==z)
        r.key(g,'esc',TITLE)
        assert g.screen()==original
        r.check(g,state)
        assert not q.data(g)[0x391]
        again=comparison(g,state)
        assert z==again
        receipt=finish(g)
        assert not any(row.startswith(MARK) for row in g.screen())
        r.emit('snapshot',tag=t,first=a,second=b,screen=z,media=m.digest(body),
               receipt=receipt,writes=g.total)


def invalid(t,case):
    first,_=sealed(t,'plain')
    second,state=sealed(t,'renew')
    body=join(first,second)
    with pc(t,body) as g:
        g.lane=1
        select(g,1,TITLE,state)
        shown=case!='old-work'
        if shown:comparison(g,state)
        if case=='replace-first':
            target=join(sealed(t,'manual')[0],second)
        elif case=='replace-second':
            target=join(first,sealed(t,'manual')[0])
        elif case=='partial':
            target=join(first,m.sets(t,'timing',step=3)[0])
        else:
            unit,sector={'old-work':(0,1),'old-seal':(4,1),'second-work':(1,21),'second-seal':(4,21)}[case]
            out=list(body)
            disk=bytearray(out[unit])
            disk[512*sector]^=1
            out[unit]=bytes(disk)
            target=tuple(out)
        assert target!=body
        for j,(old,new) in enumerate(zip(body,target,strict=True)):
            if old==new:continue
            path=g.deck.vol[j] if j<4 else g.deck.point
            with path.open('r+b',buffering=0) as f:
                assert f.write(new)==len(new)
        r.media(g,target,r.NONE)
        g.bodies=target
        key='esc' if case in ('partial','replace-first') else 'c'
        z=r.key(g,key,r.REFUSE)
        d=r.check(g,r.ZERO)
        assert not any(d[0x391:]) and not any(g.read(0x114000,12288))
        assert not any(row.startswith(MARK) for row in z)
        for k in ('c','r','y','esc'):
            g.key(k)
            sleep(.05)
            assert g.screen()==z
        receipt=finish(g)
        r.emit('invalid',tag=t,case=case,key=key,shown=shown,before=m.digest(body),
               after=m.digest(target),screen=z[3],receipt=receipt,writes=g.total)


def outside(t,lane,role,level):
    a,s=m.sets(t,step=5)
    b,_=m.sets(t,step=level)
    body=join(a,b)
    text=(r.SEALED if role==2 else r.old.KNOWN) if level==5 else (r.old.OFFER if not level else r.HOLD)
    with pc(t,body) as g:
        g.lane=lane
        select(g,role,text,s)
        saved=q.data(g)
        original=g.screen()
        g.key('c')
        sleep(.075)
        assert q.data(g)==saved and g.screen()==original
        quiet(g,s)
        receipt=finish(g)
        r.emit('outside',tag=t,lane=lane,role=role,level=level,screen=original[3],
               receipt=receipt,writes=g.total,media=m.digest(body))


def main():
    r.emit('begin',pin=PIN)
    for a,b in CASES:cold(tag(),a,b)
    for case in BAD:invalid(tag(),case)
    for lane in (0,1):
        for role in range(3):
            if (lane,role)!=(1,1):outside(tag(),lane,role,5)
    for level in (0,3):outside(tag(),1,1,level)
    r.emit('end')


if __name__=='__main__':main()
