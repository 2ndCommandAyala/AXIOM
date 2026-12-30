"""No writable disk. Grade every held-out row in the guest; score externally."""
from hashlib import sha256
import json
from pathlib import Path
from struct import pack
import sys
from observed_test import Exchange
sys.path.insert(0, str(Path('workflows/triage').resolve()))
from rank import TRAIN, DOMAIN, slates, weights, grade, advise

FIFO = list(range(8))


class RankExchange(Exchange):
    ready = 'RANK READY'
    prefix = 'GRADES '

    def verify(self, lines, field, mem):
        assert not any(x.startswith('ACTIONS') for x in lines)
        super().verify(lines, field, mem)


def packet(rows, tag=b'AX33'):
    frame = tag + pack('<H',len(rows)) + b''.join(bytes(x) for x in rows)
    return frame + bytes([sum(frame)%256,10])


def request(session, name, message, fault=None, reason=None):
    link = RankExchange(message)
    session(name,disk=link,inject=fault)
    assert link.reason==reason, (name,link.reason,reason)
    assert (link.reply is None)==(reason is not None)
    return link.reply


def controls(session, params):
    x = [(0,0,1),(1,0,1),(0,1,0),(1,1,0)]*2
    data = packet(x)
    for k, rows in [('feature-domain',DOMAIN),('capacity',DOMAIN*20),('slate',x)]:
        reply = request(session,k,packet(rows))
        assert reply==bytes(48+grade(row,params) for row in rows)
    order, ok = advise(x,reply,params)
    assert ok and sorted(order)==FIFO and order!=FIFO
    for bad in (None,b'',reply[:-1],reply+b'0',b'?'*8,reply[::-1]):
        assert advise(x,bad,params)==(FIFO,False)
    for i in FIFO:
        corrupted = bytearray(reply)
        corrupted[i] ^= 1
        assert advise(x,bytes(corrupted),params)==(FIFO,False)
    for k, msg in [('old-tag',packet(x,b'AX30')), ('empty',packet([])),
                   ('excess',packet(DOMAIN*20+x[:1])), ('partial',data[:-3]),
                   ('check',data[:-2]+bytes([data[-2]^1,10]))]:
        assert advise(x,request(session,k,msg,reason='intake'),params)==(FIFO,False)
    for row in [(2,0,0),(0,4,0),(1,0,4),(1,2,2),(1,255,1)]:
        msg = packet(x[:-1]+[row])
        result = request(session,'invalid-'+str(row),msg,reason='REJECT')
        assert advise(x,result,params)==(FIFO,False)
    for fault,reason in [('OBS_BAD','REJECT'),('OBS_LEN','REJECT'),
                         ('OBS_SPIN','TIMEOUT'),('OBS_FAULT','DENIED'),
                         ('RANK_WRONG',None)]:
        result = request(session,fault,data,fault,reason)
        if fault=='RANK_WRONG':
            assert result!=reply and set(result)<=set(b'012345')
        assert advise(x,result,params)==(FIFO,False)
    print('20 feature tuples; capacity 400; failures preserve arrival order',flush=True)


def score(session, params, seed, replace):
    name = 'independent' if replace else 'fixed'
    cases = list(slates(seed,64,replace))
    assert len(cases)==256
    features = [row for rows,_ in cases for row in rows]
    assert len(features)==2048
    reports = []
    totals = dict(arrival=0,silent=0,depletion=0,model=0)
    # Send 32 complete slates per frame, grouped only for transport.
    for start in range(0,len(features),256):
        rows = features[start:start+256]
        raw = request(session,f'{name}-{start//256}',packet(rows))
        for j in range(0,256,8):
            x,y = cases[(start+j)//8]
            grades = raw[j:j+8]
            model,ok = advise(x,grades,params)
            assert ok, 'numerical discrepancy; no qualification'
            orders = dict(arrival=FIFO,silent=sorted(FIFO,key=lambda k:-x[k][0]),
                          depletion=sorted(FIFO,key=lambda k:x[k][2]-x[k][1]),model=model)
            for rule,order in orders.items():
                assert sorted(order)==FIFO
                totals[rule] += sum(y[i] for i in order[:2])
            reports.append(dict(features=x,labels=y,grades=grades.decode(),orders=orders))
    assert len(reports)==256
    encoded = ''.join(json.dumps(r,sort_keys=True)+'\n' for r in reports).encode()
    path = Path(f'build/rank-{name}.jsonl')
    path.write_bytes(encoded)
    result = dict(population=name,seed=seed,positions=512,hits=totals,
                  escalations=sum(sum(y) for _,y in cases),
                  margin=totals['model']-max(totals[k] for k in totals if k!='model'),
                  sha256=sha256(encoded).hexdigest())
    print(json.dumps(result,sort_keys=True),flush=True)
    return result


def run(session, original, check_only):
    params = weights()
    controls(session,params)
    if check_only:
        return
    seeds = [int(x) for x in Path('workflows/triage/rank.order').read_text().split()]
    assert len(seeds)==2 and len({TRAIN,*seeds})==3 and all(0<=x<2**64 for x in seeds)
    results = [score(session,params,s,replace) for s,replace in zip(seeds,[False,True],strict=True)]
    assert results[0]['escalations']==1024
    decision = 'evaluate further' if all(r['margin']>=26 for r in results) else 'retain arrival order'
    report = dict(image=sha256(original).hexdigest(),results=results,decision=decision)
    Path('build/rank-result.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print(decision,flush=True)
