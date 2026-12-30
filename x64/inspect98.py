"""Read-only 97 preflight. Use known synthetic sealed copies, no guest writes."""
import sys,json
from pathlib import Path
from time import sleep
sys.path.insert(0,str(Path('x64').resolve()))
from device97 import m,r,PIN,one,join,pc,select,halt

assert __debug__
def sealed(t,name):
    if name=='veto':return m.sets(t,'veto',step=5)
    return one(t,'timing',name!='plain',3,2 if name=='manual' else 0,True)


def main():
    groups=[]
    for x in map(json.loads,Path('evidence/rehearsal/two97.jsonl').read_text().splitlines()):
        if x['kind']=='pair':t=x['tag'];a,b=x['cases']
        if x['kind']=='sealed':
            assert x['tag']==t
            groups.append((t,a,b,x['media']))
    assert len(groups)==4
    for t,a,b,media in groups:
        first,y=sealed(t,a)
        second,z=sealed(t,b)
        body=join(first,second)
        assert m.digest(body)==media
        for lane,state in enumerate((y,z)):
            with pc(t,body) as g:
                g.lane=lane
                select(g,1,r.old.KNOWN,state)
                expect=g.screen()
                d=r.check(g,state)
                if lane:assert g.read(0x116d39,512)==first[4][512:1024]
                for key in ('c','r','y','spc'):
                    g.key(key)
                    sleep(.07)
                    assert g.screen()==expect and r.check(g,state)==d
                g.key('f10')
                receipt=halt(g,body,r.NONE,0)
                r.emit('read',pin=PIN,tag=t,lane=lane,title=expect[1],status=expect[3],
                       flags=expect[5],state=state.hex(),rows=expect[16:21],media=media,receipt=receipt)


if __name__=='__main__':main()
