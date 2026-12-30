"""Can an ordered notice list alone identify the reviewed input?"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from record82 import CASES,INPUTS,record
from reference80 import monitor,observe

assert __debug__


def compare():
    step=monitor.load_policy()
    def checked(tag,tokens):
        state=record(tag,2*len(tokens))[1]
        assert state[0]==2 and state[2]==state[3]==state[4]
        names=monitor.ACTIONS
        wire=tuple(('AB'[state[i]],state[i+1],names[state[i+2]])
                   for i in range(128,128+4*state[23],4))
        _,out,_,_=observe(step,tokens)
        assert wire==tuple(t for _,t in out)
        return wire
    hits=[]
    count=0
    for name,(row,raw,model) in CASES.items():
        tokens=raw.split()
        before=checked(name,tokens)
        same=0
        for i,token in enumerate(tokens):
            for signal in 'VFCD':
                if signal==token[-1]: continue
                changed=tokens.copy()
                changed[i]=token[:3]+signal
                assert changed!=tokens
                INPUTS['variant']=(row,' '.join(changed),model)
                same+=int(checked('variant',changed)==before)
                count+=1
        hits.append(same)
        print(name,same,'of',3*len(tokens))
    del INPUTS['variant']
    assert hits==[2,2,2,1,9,6,8,2] and count==123
    print('same ordered proposals despite different input:',sum(hits),'of',count)


if __name__=='__main__': compare()
