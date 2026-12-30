"""Offline acceptance oracle only. Never drives a guest or sends a request."""
from collections import Counter
from contextlib import closing
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(Path(__file__).resolve().parent))
import triage as monitor

assert __debug__
TRACE=('B00C','A09F','B09D','A10C','A10C','A10V','B10D','A11V')
ACTIONS=('open','open','hold','escalate','replay','refuse','hold','recover')
NOTICES=(('B',0,'open'),('A',9,'open'),('A',10,'escalate'),('A',11,'recover'))


def classify(label,notices,accepted,receipts):
    """The caller supplies independently observed committed prefixes.
    Output is a diagnosis, never authorization to retry or transmit."""
    if accepted is None or receipts is None:
        return 'unavailable'
    if not label or notices!=NOTICES[:len(notices)]:
        return 'conflict'
    expected=tuple((label,*item) for item in notices)
    if accepted!=expected[:len(accepted)] or receipts!=expected[:len(receipts)]:
        return 'conflict'
    gap=len(accepted)-len(receipts)
    if gap<0:
        return 'unsupported-receipt'
    if gap>1:
        return 'unexpected-gap'
    if gap==1:
        return 'acceptance-without-receipt'
    if not expected:
        return 'nothing-proposed'
    return 'all-recorded' if accepted==expected else 'pending'


def check_host():
    lib=ROOT/'build/triage.so'
    assert sha256(lib.read_bytes()).hexdigest()=='14faa42856582617ebded4cef7ff473ab9dc8b951ef541f3de2a5aaa89811c95'
    step=monitor.load_policy()
    for split in range(1,len(TRACE)):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'synthetic.db'
            prior={'jobs':{},'paused':False,'proposals':[]}
            proposals=[]
            for start,end in ((0,split),(split,len(TRACE))):
                with closing(monitor.open_db(path,create=start==0)) as db:
                    assert monitor.status(db)==prior
                    for i in range(start,end):
                        e=TRACE[i]
                        j,k,s=e[0],int(e[1:3]),'VFCD'.index(e[3])
                        try:
                            res=monitor.ingest(db,[(i+1,j,k,s)],step)
                        except ValueError as exc:
                            assert str(exc)=='conflicting event for a recorded sequence'
                            decision,new='refuse',[]
                        else:
                            decision,new=res['decisions'][0][1],res['new_proposals']
                        assert decision==ACTIONS[i]
                        want=[list(NOTICES[len(proposals)])] if i in (0,1,3,7) else []
                        assert new==want
                        proposals+=want
                        state=monitor.status(db)
                        assert state['proposals']==proposals
                        if i in (4,5):
                            assert state==prior
                        prior=state
            assert prior['jobs']=={'B':[10,'critical'],'A':[11,'verified']}
            assert proposals==list(map(list,NOTICES))
            with closing(monitor.open_db(path)) as db:
                assert db.execute('SELECT count(*) FROM history').fetchone()==(6,)
    print('host: 7 restart boundaries; 8 decisions, 6 admissions, 4 proposals per run')


def check_ledger():
    key='fixture-01'
    all_rows=tuple((key,*n) for n in NOTICES)
    counts=Counter(classify(key,NOTICES,all_rows[:n],all_rows[:r])
                   for n in range(5) for r in range(5))
    assert counts=={'unsupported-receipt':10,'acceptance-without-receipt':4,
                    'unexpected-gap':6,'pending':4,'all-recorded':1}
    assert classify(key,NOTICES,all_rows[:3],all_rows[:2])=='acceptance-without-receipt'
    assert classify(key,NOTICES,None,all_rows)=='unavailable'
    assert classify(key,NOTICES[:2],all_rows[:3],all_rows[:2])=='conflict'
    for row in (('fixture-02','A',10,'escalate'),(key,'A',0,'escalate'),
                (key,'B',10,'escalate'),(key,'A',10,'recover'),all_rows[1]):
        bad=all_rows[:2]+(row,)
        assert classify(key,NOTICES,bad,all_rows[:2])=='conflict'
        assert classify(key,NOTICES,all_rows[:3],bad)=='conflict'
    print('ledger:',dict(counts),'10 altered prefixes refused, unavailable and stale-source checks passed')


if __name__=='__main__':
    check_host()
    check_ledger()
