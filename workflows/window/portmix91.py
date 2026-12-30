"""Preflight only: byte equality of the four recoverable disk images."""
from collections import Counter
from itertools import product
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from record88 import digest
from ports91 import files


def run():
    # Synthetic fixture, one set, eight completed workers, no advisory mode.
    labels='91AB00CD'
    clean=[tuple(digest(files(labels,'compat','',k)[0])) for k in range(9)]
    seals=[tuple(digest(files(labels,'compat','',progress=i)[0])) for i in range(5)]
    assert clean[-1]==seals[0]
    expected={row:name for row,name in zip(clean+seals[1:],
        ['empty']+['locked']*7+['complete']+['partial']*3+['sealed'],strict=True)}
    assert len(expected)==13
    alternatives=[sorted({row[i] for row in expected}) for i in range(4)]
    sizes=list(map(len,alternatives))
    assert sizes==[9,3,9,3]
    counts=Counter(expected.get(x,'unmatched') for x in product(*alternatives))
    print('distinct volumes per slot',sizes,'combinations',sum(counts.values()))
    print('whole-state byte matches',dict(sorted(counts.items())))
    # An offline copy of both blank review images after acceptance is
    # indistinguishable from legitimate pre-acceptance media.
    restored=tuple((seals[4] if i%2==0 else clean[0])[i] for i in range(4))
    assert restored==clean[-1] and restored!=seals[4]
    print('two blank review restores reproduce the complete unaccepted state')


if __name__=='__main__':run()
