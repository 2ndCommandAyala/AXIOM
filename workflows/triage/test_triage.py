"""No live inputs. Exercise portable decisions, durable restarts and manual stop."""
import csv
import ctypes as C
import json
import random
import sqlite3
import subprocess as sp
import sys
import tempfile
import unittest
from pathlib import Path

from triage import HERE, HEADER, ACTIONS, SIGNALS, State, load_policy


def cli(*args):
    return [sys.executable, str(HERE / "triage.py"), *map(str, args)]


def invoke(*args, reject=False):
    p = sp.run(cli(*args), capture_output=True, text=True, timeout=12)
    if reject:
        if p.returncode != 1 or p.stdout or not p.stderr.startswith("Triage stopped:"):
            raise AssertionError((args[0], p.returncode, p.stderr))
        return
    if p.returncode or p.stderr:
        raise AssertionError((args[0], p.returncode, p.stderr))
    return json.loads(p.stdout)


with (HERE / "events.csv").open(newline="") as f:
    reader = csv.reader(f)
    assert next(reader) == HEADER + ["expected"]
    labeled = list(reader)
ROWS = [row[:4] for row in labeled]
EXPECTED = [[int(row[0]), row[4]] for row in labeled]
PROPOSALS = [["A", 2, "open"], ["B", 1, "open"], ["A", 5, "escalate"],
             ["B", 2, "recover"], ["A", 7, "recover"], ["B", 3, "open"]]
FINAL = {"jobs": {"A": [8,"verified"], "B": [4,"failed"]},
         "proposals": PROPOSALS, "paused": False}

# Exit without interpreter cleanup while committing, or after the durable
# transaction but before printing the acknowledgment. No crash hooks in CLI.
CUT = """
import os,sys
from pathlib import Path
from triage import open_db, ingest, read_events, load_policy
db = open_db(Path(sys.argv[1]))
if sys.argv[3]=='before':
    db.set_trace_callback(lambda sql: os._exit(71) if sql == 'COMMIT' else None)
ingest(db,read_events(Path(sys.argv[2])),load_policy())
os._exit(72)
"""


class Workflow(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.db = self.root / "trial.db"
        self.empty = invoke("init", self.db)

    def csv(self, rows):
        p = self.root / "input.csv"
        with p.open("w",newline="") as f:
            csv.writer(f).writerows([HEADER,*rows])
        return p

    def test_original_and_replay(self):
        f = self.csv(ROWS)
        out = invoke("ingest", self.db, f)
        self.assertEqual(out, {"decisions": EXPECTED, "new_proposals": PROPOSALS})
        repeat = invoke("ingest", self.db, f)
        self.assertEqual(repeat["new_proposals"], [])
        self.assertEqual(repeat["decisions"], [[i,"replay"] for i in range(1,17)])
        self.assertEqual(invoke("status", self.db), FINAL)

    def test_restart_at_every_boundary(self):
        actual = []
        for row, expected in zip(ROWS, EXPECTED, strict=True):
            event = self.csv([row])
            out = invoke("ingest", self.db, event)
            actual.extend(out["new_proposals"])
            self.assertEqual(out["decisions"], [expected])
            self.assertEqual(invoke("ingest", self.db, event),
                             {"decisions":[[expected[0],"replay"]],"new_proposals":[]})
        self.assertEqual(actual, PROPOSALS)
        self.assertEqual(invoke("status", self.db), FINAL)

    def test_commit_cutoffs(self):
        for side,code in (("before",71),("after",72)):
            path = self.root / (side+".db")
            invoke("init", path)
            data = self.csv(ROWS)
            p = sp.run([sys.executable,"-c",CUT,path,data,side],cwd=HERE,timeout=12)
            self.assertEqual(code, p.returncode)
            self.assertEqual(invoke("status",path), self.empty if side=="before" else FINAL)
            repeat = invoke("ingest",path,data)
            self.assertEqual(repeat["new_proposals"],PROPOSALS if side=="before" else [])
            self.assertEqual(invoke("status",path), FINAL)

    def test_pause_restore(self):
        snap = self.root / "snap.db"
        restored = self.root / "restored.db"
        invoke("ingest",self.db,self.csv(ROWS[:9]))
        invoke("snapshot",self.db,snap,reject=True)
        paused = invoke("pause",self.db)
        self.assertTrue(paused["paused"])
        tail = self.csv(ROWS[9:])
        invoke("ingest",self.db,tail,reject=True)
        invoke("snapshot",self.db,snap)
        invoke("snapshot",self.db,snap,reject=True)
        invoke("restore",snap,restored)
        invoke("ingest",restored,tail,reject=True)
        self.assertEqual(invoke("status",restored),paused)
        invoke("resume",restored)
        self.assertEqual(invoke("ingest",restored,tail)["new_proposals"],PROPOSALS[3:])
        self.assertEqual(invoke("status",restored),FINAL)
        self.assertEqual(invoke("status",self.db),paused)

    def test_invalid_and_conflict(self):
        invoke("ingest",self.db,HERE/"events.csv",reject=True)
        for row in [(2,"A",1,"critical"),(2,"B",-1,"failed"),(2,"C",2**63,"failed"),
                    (2,"A",2,"success"),(2,"",1,"failed"),(1,"B",9,"failed")]:
            invoke("ingest",self.db,self.csv([ROWS[0],row]),reject=True)
            self.assertEqual(invoke("status",self.db),self.empty)
        foreign = self.root / "other"
        foreign.write_bytes(b'not an AXIOM DB')
        invoke("init",foreign,reject=True)
        invoke("status",foreign,reject=True)
        self.assertEqual(foreign.read_bytes(),b'not an AXIOM DB')

    def test_unknown_and_limits(self):
        invoke("ingest",self.db,self.csv([(1,"C",0,"finished")]))
        self.assertEqual(invoke("status",self.db)["jobs"]["C"],[0,"unknown"])
        high=2**63-1
        out=invoke("ingest",self.db,self.csv([(2,"C",high-1,"critical"),
                                             (3,"C",high,"failed"),(4,"C",1,"verified")]))
        self.assertEqual(out["decisions"],[[2,"open"],[3,"update"],[4,"replay"]])
        self.assertEqual(invoke("status",self.db)["jobs"]["C"],[high,"failed"])

    def test_two_importers(self):
        f=self.csv(ROWS)
        procs=[sp.Popen(cli("ingest",self.db,f),stdout=sp.PIPE,stderr=sp.PIPE) for _ in range(2)]
        emitted=[]
        for p in procs:
            out,err=p.communicate(timeout=12)
            self.assertEqual((p.returncode,err),(0,b""))
            emitted.extend(json.loads(out)["new_proposals"])
        self.assertEqual(emitted,PROPOSALS)
        self.assertEqual(invoke("status",self.db),FINAL)

    def test_reference_differential(self):
        rng=random.Random(25)
        counter={name:0 for name in "ABCDEFGH"}
        samples=[]
        for i in range(4096):
            job=rng.choice(tuple(counter))
            if samples and i%7==0:
                _,job,seq,signal=rng.choice(samples)
            else:
                counter[job]+=1
                seq=counter[job]
                signal=rng.choice(SIGNALS)
            samples.append((i,job,seq,signal))
        ref=sqlite3.connect(":memory:")
        ref.execute("CREATE TABLE events(arrival INTEGER,job TEXT,seq INTEGER,signal TEXT)")
        ref.executemany("INSERT INTO events VALUES(?,?,?,?)",samples)
        want=ref.execute((HERE/"reference.sql").read_text()).fetchall()
        ref.close()
        got=invoke("ingest",self.db,self.csv(samples))
        self.assertEqual(got["decisions"], list(map(list,want)))
        self.assertEqual(set(a for _,a in want),set(ACTIONS))
        invoke("ingest",self.db,self.csv(samples+[(4096,"A",5000,"failed")]),reject=True)

    def test_invalid_core_state(self):
        step=load_policy()
        for seq,level,n,signal in [(-2,3,0,0),(-1,1,0,1),(0,4,1,1),(0,1,-1,0),(0,1,1,99)]:
            s=State(seq,level)
            self.assertEqual(step(C.byref(s),n,signal),-1)
            self.assertEqual((s.seq,s.level),(seq,level))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("tests require assertions")
    unittest.main(verbosity=2)
