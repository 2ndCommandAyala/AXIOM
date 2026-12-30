"""Compare independently audited logs. No guest execution or verdict channel."""
from collections import Counter
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit87 import PIN as OLD
from audit88 import PIN as NEW
from draw87 import STRATA

assert __debug__


def read(path,pin):
    head,*rows,end=map(json.loads,Path(path).read_text().splitlines())
    assert head['pin']==pin and end==dict(kind='passed',sessions=69,visits=207)
    records={r['case'][:-9]:r for r in rows if r.get('case','').endswith('/dispatch')}
    assert len(records)==69
    return head,records


def data(v):
    s=bytes.fromhex(v['state'])
    slots=[s[i:i+8] for i in range(32,32+8*s[2],8)]
    times=[x[5] for x in slots]
    semantics=[x[:4]+x[6:] for x in slots]
    due=[s[20+x[0]] for x in slots]
    return s,slots,times,semantics,[max(0,t-d) for t,d in zip(times,due)]


def compare(path,previous,current):
    before,a=read(previous,OLD)
    after,b=read(current,NEW)
    inputs=json.loads(Path(path).read_text())
    assert before['inputs']==after['inputs']==inputs
    assert set(before['tags']).isdisjoint(after['tags'])
    for cohort in STRATA:
        stats=Counter()
        for key,row,raw in inputs['shifts']:
            if not key.startswith(cohort):continue
            assert a[key+'/ab']['state']==b[key+'/ab']['state']
            original,old,new=(data(r) for r in (a[key+'/ab'],a[key+'/w'],b[key+'/w']))
            assert original[3]==old[3]==new[3]
            assert new[0][25]==old[0][25]
            assert not old[0][24] or new[0][24]
            stats['shifts']+=1
            stats['old_veto']+=bool(old[0][24])
            stats['new_veto']+=bool(new[0][24])
            stats['old_changes']+=old[0][7]
            stats['new_changes']+=new[0][7]
            stats['changed_reason']+=int(0<new[0][24]<old[0][24])
            newly=bool(new[0][24] and not old[0][24])
            if newly:
                assert new[2]==original[2] and new[1][new[0][24]-1][2]==2
                print('new veto',key,'position',new[0][24])
            else:
                assert old[2]==new[2]
            for i,slot in enumerate(original[1]):
                notice=slot[3] in (4,5,6,7)
                stats['reports']+=1
                stats['notices']+=notice
                critical=slot[2]==2
                stats['critical']+=critical
                if critical:assert new[2][i]<=original[2][i]
                for label,arm in (('ab',original),('old',old),('new',new)):
                    assert arm[4][i]<=original[4][i]
                    stats[label+'_critical_later']+=int(critical and arm[2][i]>original[2][i])
                    if notice:
                        stats[label+'_late_notices']+=int(arm[4][i]>0)
                        stats[label+'_notice_loss']+=arm[4][i]
                        stats[label+'_notices_later']+=int(arm[2][i]>original[2][i])
                if key=='requested14' and raw=='B62F A55F A56V B62F A57C B63F B66D A58F' and i==4:
                    assert (original[2][i],old[2][i],new[2][i])==(6,7,6)
        assert stats['shifts']==16
        print(cohort,json.dumps(stats,sort_keys=True))


if __name__=='__main__':compare(*sys.argv[1:])
