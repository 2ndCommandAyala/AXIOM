"""Locate the negative result. This diagnostic cannot qualify the policy."""
from pathlib import Path
import json,sys
assert __debug__


def inspect(path):
    data=[json.loads(x) for x in path.read_text().splitlines()]
    assert data[-1]=={'kind':'passed','boots':3}  # driver only
    assert data[-2]['key']=='f10' and data[-2]['mode']==2
    assert (data[-2]['jobs'],data[-2]['arms'],data[-2]['models'])==(336,570,6)
    def phase(name):
        shifts=[d for d in data if d.get('phase')==name]
        assert len(shifts)==28
        return shifts
    baseline=phase('original')
    def meaning(d):
        return (d['row'],d['events'],[s[:4]+s[6:] for s in d['slots']],
                d['last'],d['levels'],[s[:3] for s in d['notices']])
    def timing(d):
        return d['finish'],d['order'],[s[4:6] for s in d['slots']],d['notices']
    for x,y in [('first','refused'),('second','downgrade'),('original','restored')]:
        assert list(map(timing,phase(x)))==list(map(timing,phase(y)))
        for tag in (x,y):
            assert list(map(meaning,phase(tag)))==list(map(meaning,baseline))
    found=[]
    for older,newer in [('original','first'),('first','second')]:
        for k,(before,after) in enumerate(zip(phase(older),phase(newer)),1):
            for index,(a,b) in enumerate(zip(before['slots'],after['slots'])):
                due=int(before['row'][a[0]+2])
                if max(0,b[5]-due)<=max(0,a[5]-due): continue
                assert a[0]==1 and a[2:4]==[2,4] and b[5]==a[5]+1 and b[4]<a[4]
                assert all([1,a[1],3,s[5]] in d['notices'] for s,d in ((a,before),(b,after)))
                record=(newer,k,before['row'],index+1,due,a[5],b[5])
                found.append(record)
                print(newer,'shift',k,'row',before['row'],'report',index+1,
                      'deadline',due,'private',a[4],b[4],'review',a[5],b[5])
    assert found==[('first',3,'1141',2,1,2,3),('first',7,'1141',3,1,3,4),
                   ('second',11,'1142',2,2,2,3),('second',15,'1142',3,2,3,4),
                   ('second',25,'1251',2,1,2,3)]
    print('NEGATIVE: 5 later critical openings; not eligible for promotion')


if __name__=='__main__':
    assert len(sys.argv)>1
    for arg in sys.argv[1:]: inspect(Path(arg))
