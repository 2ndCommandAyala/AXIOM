"""Protocol 1: fixed episode labels, seeded presentation, no delivery."""
import argparse
from collections import Counter
from contextlib import closing
from dataclasses import dataclass
import json
from pathlib import Path
import random
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from triage import open_db, load_policy, status
from adapter import Observation, feed

# Expected actions are episode annotations, not computed from the policy.
EPISODES = (
    ("FG", ("open","recover")),
    ("SG", ("open","recover")),
    ("FS?SSG", ("open",None,None,"escalate",None,"recover")),
    ("?G", (None,None)),
    ("SFSG", ("open",None,"escalate","recover")),
)
SILENT = ("missing","stale","foreign","truncated","changed","schema")


@dataclass(frozen=True)
class Case:
    job: str
    seq: int
    action: str
    expected: str | None
    replay: bool = False


def schedule(seed):
    rng = random.Random(seed)
    queues = {}
    for job in "ABCDEFGH":
        faults, episodes = list(SILENT), list(EPISODES)
        rng.shuffle(faults)
        rng.shuffle(episodes)
        seq = 1
        good = Case(job,seq,"good",None)
        queue = [good]
        for pattern, labels in episodes:
            for letter,label in zip(pattern,labels,strict=True):
                seq += 1
                action = faults.pop() if letter=="S" else {"?":"gap","G":"good","F":"failed"}[letter]
                item = Case(job,seq,action,label)
                queue.append(item)
                if label == "open":
                    queue.append(Case(job,good.seq,"good",None,True))
                    queue.append(Case(job,seq,action,None,True))
                if action == "good":
                    good = item
        assert not faults and seq==17 and len(queue)==25
        queues[job] = queue
    batch = []
    while queues:
        job = rng.choice(sorted(queues))
        batch.append(queues[job].pop(0))
        if not queues[job]:
            del queues[job]
    assert Counter(c.expected for c in batch)=={None:120,"open":32,"escalate":16,"recover":32}
    return batch


def materialize(folder, case):
    """Validate injection separately from the adapter's restore and policy."""
    job, seq, action = case.job, case.seq, case.action
    folder.mkdir()
    artifact = folder / "copy.db"
    if action == "gap":
        return Observation(job,seq,None), artifact
    proc = subprocess.run([sys.executable,"-I",str(HERE/"worker.py"),job,str(seq),action],
                          cwd=folder, timeout=10, capture_output=True)
    assert proc.returncode==(17 if action=="failed" else 0) and not proc.stderr and not proc.stdout
    if action in ("failed","missing"):
        assert not artifact.exists()
    elif action=="truncated":
        assert artifact.stat().st_size==256
    else:
        with closing(sqlite3.connect(artifact.as_uri()+"?mode=ro",uri=True)) as db:
            assert db.execute("PRAGMA quick_check").fetchone()==("ok",)
            if action=="schema":
                assert db.execute("SELECT name FROM sqlite_schema").fetchall()==[("old_format",)]
            else:
                j,n,text = db.execute("SELECT * FROM receipt").fetchone()
                observed = (j==job, n==seq, text==f"{job}/{seq}/complete")
                assert observed=={"good":(True,True,True), "stale":(True,False,True),
                                  "foreign":(False,True,True), "changed":(True,True,False)}[action]
    return Observation(job,seq,proc.returncode),artifact


def replay(path, inputs, proof):
    step = load_policy()
    decisions = []
    for part in (0,1):
        with closing(open_db(path, create=(part==0))) as db:
            for i in range(part*100,(part+1)*100):
                obs, artifact = inputs[i]
                decisions.append(feed(db,step,i+1,obs,artifact if proof else None))
    with closing(open_db(path)) as db:
        before = status(db)
        extras = 0
        for i,(obs,artifact) in enumerate(inputs,1):
            extras += feed(db,step,i,obs,artifact if proof else None) is not None
        assert status(db)==before
    return decisions, extras


def score(cases, decisions, extras):
    result = dict(matched=0,missed_open=0,missed_escalate=0,missed_recover=0,
                  extra_notices=0,false_recoveries=0,redelivery_notices=0,repeat_notices=extras)
    for item,actual in zip(cases,decisions,strict=True):
        if item.replay and actual:
            result["redelivery_notices"] += 1
        if actual==item.expected:
            result["matched"] += int(actual is not None)
            continue
        if item.expected:
            result["missed_"+item.expected] += 1
        if actual:
            result["false_recoveries" if actual=="recover" else "extra_notices"] += 1
    return result


def run(seed):
    cases = schedule(seed)
    with TemporaryDirectory() as td:
        root = Path(td).resolve()
        cache = {}
        inputs = []
        for case in cases:
            key = case.job,case.seq
            if not case.replay:
                assert key not in cache
                cache[key] = materialize(root/str(len(cache)), case)
            inputs.append(cache[key])
        assert len(cache)==136 and sum(o.exit_code is not None for o,_ in cache.values())==120
        exits,e1 = replay(root/"exit.db", inputs, False)
        proofs,e2 = replay(root/"proof.db", inputs, True)
    report = {"seed":seed,"observations":len(cases),"worker_runs":120,
              "exit":score(cases,exits,e1),"proof":score(cases,proofs,e2)}
    return report, [[i,c.job,c.seq,c.action,c.replay,c.expected,a,b] for i,(c,a,b) in
                    enumerate(zip(cases,exits,proofs,strict=True),1)]


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    p = argparse.ArgumentParser()
    p.add_argument("seed",type=int)
    p.add_argument("--records",type=Path)
    a = p.parse_args()
    report, records = run(a.seed)
    if a.records:
        with a.records.open("x") as f:
            json.dump({"report":report,"records":records},f,indent=1)
    print(json.dumps(report,sort_keys=True))
    if report["proof"]["matched"]!=80 or any(v for k,v in report["proof"].items() if k!="matched"):
        sys.exit(1)
