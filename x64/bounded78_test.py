"""Status-last release. Reuse the original full Shift assertions unchanged."""
from work78_test import (desk,Shift,emit,ASK,STOP,CANCEL,PHASES,ROWS,draw,
                         Path,sha256,sys,json,product,safe)
assert __debug__
RELEASE=Path('build/bounded78.img').read_bytes()
PIN=sha256(RELEASE).hexdigest()
assert PIN=='d09961ce76522ac80742a3e42d2a58d86b34850325aff046fc908661e7add5cd'


def controls():
    for state in ('entry','proposal','held','boot','queued'):
        with desk.boot(RELEASE) as g:
            sh=Shift(g)
            sh.activate()
            if state=='boot':
                continue
            if state=='entry':
                sh.enter('1141')
            elif state=='proposal':
                sh.key('v',ASK,1)
            elif state=='held':
                sh.run('1141021534','stop-control')
                sh.activate()
                sh.enter('1141021534')
                g.key('ret')
                g.wait(lambda r:r[3].startswith('INCOMPLETE. Policy'))
                sh.active=False
                sh.arms+=2
            before=g.read(0x100260,48)
            if state=='queued':
                # F10 arrives with the request, before the model returns.
                sh.arms+=1
                sh.models+=1
                sh.active=False
                g.key('v+f10')
                sh.read(STOP,2)
            else:
                sh.key('f10',STOP,2)
            g.key('y')
            sh.read(STOP,2)
            assert 'HLT=1' in g.call('human-monitor-command',**{'command-line':'info registers'})
            assert before==g.read(0x100260,48)
            safe(g)
    with desk.boot(RELEASE) as g:
        sh=Shift(g)
        assert not any(g.read(0x100260,48))
        sh.key('v',ASK,1)
        sh.key('esc',CANCEL)
        sh.activate()
        sh.enter('11')
        sh.key('ret','Invalid input.')
        for value in ('0','15','110','1149','11416','11410000111'):
            sh.key('d','Type 10 digits',3)
            g.type(value)
            sh.read('Invalid input.')
        sh.enter('1141001534')
        sh.key('esc',CANCEL)
        sh.key('t','Proposer stopped.')
        sh.run('1141001534','lost-model')
        sh.key('f10',STOP,2)
    emit('controls',boots=6,invalid=7,stops=5)


def exercise(saved):
    with desk.boot(RELEASE) as g:
        sh=Shift(g)
        sh.activate()
        values=json.loads(saved.read_text()) if saved else draw()
        assert len(values)==24 and all(len(n)==4 and n.isascii() and n.isdigit() for n in values)
        emit('inputs',values=values,replay=saved is not None)
        cases=[r+str(a)+str(b)+n for (r,a,b),n in zip(product(ROWS,range(2),range(2)),values)]
        for phase in PHASES:
            if phase in ('original','restored'):
                sh.key('f4','Original policy restored.')
            elif phase=='approved':
                sh.activate()
            else:
                sh.key('c','Policy refused.')
            for digits in cases:
                sh.run(digits,phase)
        for i,(fault,who) in enumerate(product(range(2,6),range(2))):
            sh.activate()
            sh.run('1141'+(str(fault)+'0' if who else '0'+str(fault))+values[16+i],
                   'second' if who else 'first')
        assert (sh.jobs,sh.arms,sh.models)==(132,441,11)
        sh.key('f10',STOP,2)
    emit('passed',boots=1)


if __name__=='__main__':
    emit('start',image=PIN)
    controls()
    for file in sys.argv[1:]:
        exercise(Path(file))
    exercise(None)
