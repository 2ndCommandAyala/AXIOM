"""Recount the fixed trial without importing the scorer, adapter or policy."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent
SEED = 3499638060
DIGEST = "989f561a15e2c8367b5a4929f734a8d96bf7b76bcc8ba28a00a4a490e75686d5"


def recount(path):
    packet = json.loads(path.read_bytes())
    records = packet["records"]
    assert len(records)==200 and packet["report"]["seed"]==SEED
    assert packet["report"]["worker_runs"]==120
    assert packet["report"]["observations"]==200
    streak = defaultdict(int)
    observations = {}
    wanted = set()
    seen = {"exit":set(), "proof":set()}
    for idx,row in enumerate(records,1):
        i,job,seq,action,replayed,label,exit_action,proof_action = row
        assert i==idx and job in set("ABCDEFGH")
        key = job,seq
        assert replayed == (key in observations)
        expected = None
        if replayed:
            assert observations[key]==action
        else:
            assert seq==1+sum(1 for j,_ in observations if j==job)
            observations[key]=action
            if action=="good":
                if streak[job]:
                    expected="recover"
                streak[job]=0
            elif action!="gap":
                streak[job]+=1
                expected={1:"open",3:"escalate"}.get(streak[job])
        assert expected==label
        if expected:
            wanted.add((i,job,seq,expected))
        for name,answer in (("exit",exit_action),("proof",proof_action)):
            if answer:
                seen[name].add((i,job,seq,answer))
    assert len(observations)==136 and sum(streak.values())==0
    for job in "ABCDEFGH":
        assert Counter(a for (j,_),a in observations.items() if j==job)=={
            "good":6, "failed":3, "gap":2, "missing":1, "stale":1, "foreign":1,
            "truncated":1, "changed":1, "schema":1}
    assert Counter(x[3] for x in wanted)=={"open":32,"escalate":16,"recover":32}
    for name,actual in seen.items():
        missed = Counter(a for _,_,_,a in wanted-actual)
        extra = Counter(a for _,_,_,a in actual-wanted)
        score = packet["report"][name]
        assert len(actual & wanted)==score["matched"]
        assert all(missed[a]==score["missed_"+a] for a in ("open","escalate","recover"))
        assert extra["recover"]==score["false_recoveries"]
        assert len(actual-wanted)-extra["recover"]==score["extra_notices"]
        assert not any(records[i-1][4] for i,_,_,_ in actual)
        assert score["redelivery_notices"]==score["repeat_notices"]==0
        print(name, len(actual & wanted), "matched;", dict(missed), "missed;", dict(extra), "extra")
    assert wanted==seen["proof"]
    assert sha256(path.read_bytes()).hexdigest()==DIGEST, "not the frozen trial record"


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    if len(sys.argv)==2:
        recount(Path(sys.argv[1]))
    else:
        with TemporaryDirectory() as d:
            p = Path(d)/"records.json"
            subprocess.run([sys.executable,HERE/"trial.py",str(SEED),"--records",p],check=True)
            recount(p)
