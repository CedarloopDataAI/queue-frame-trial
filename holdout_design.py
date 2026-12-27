"""Generate a completely paired, deterministic decision experiment. Python 3.13+."""
import argparse
import hashlib
import json
import sys
from fractions import Fraction as F
from itertools import product
from pathlib import Path


SRC = '31a25e2038fe7c1e89965b9f1e69ca21f9af3a29'
ENGINE = '256990b922d652127838d79b98d0bab56ea82835dc93fdc53d0cd5650232e0fc'
SYS = ('You operate a routing desk. Choose the option with smaller expected total time '
       'from joining until service finishes for the target in the question. '
       'Answer with exactly A or B. No explanation.')
NOTE = ('Scope rule: long-run means apply to ordinary arrivals. For a new job seeing '
        'a known line now, its expected total time is (jobs in system + 1) / service rate, '
        'including residual service. Ignore long-run means in that case.')
FRAMES = [
    ('Which desk is faster for a typical future arrival in steady state at a randomly '
     'sampled arrival epoch? Average over all line lengths. The snapshot is unrelated.',
     'Which desk is faster for one job joining immediately behind the observed jobs? '
     'Condition on the snapshot.'),
    ('Choose the lower population mean over ordinary incoming tickets in equilibrium, '
     'without conditioning on the picture below.',
     'A single extra ticket goes to the back of one line at this instant. '
     'Use the displayed counts to choose its smaller expected completion time.')]
ARMS = ('none','engine','note','both')


def encoded(x):
    return json.dumps(x,sort_keys=True,allow_nan=False,separators=(',',':'))


def key(x):
    return hashlib.sha256(encoded(x).encode()).hexdigest()


def build():
    """Select 48 holdout pairs, balanced by which service rate is larger. No model feedback."""
    rates = [(m-u,m) for m in (6,8,10,11,13,14) for u in (1,2,3,4,5,6) if m>u]
    def mean(a,b):
        return F(1,b-a)
    def soon(a,b,n):
        return F(n+1,b)
    groups = {-1:[],1:[]}
    for p,q in product(rates,repeat=2):
        # Before mirroring, left is always the long-run winner.
        if not mean(*p)<mean(*q) or p[1]==q[1]:
            continue
        if not F(5,4)<=mean(*q)/mean(*p)<=3:
            continue
        buckets = {'agree':[], 'oppose':[]}
        for x,y in product(range(7),repeat=2):
            u,v = soon(*p,x),soon(*q,y)
            if not F(5,4)<=max(u,v)/min(u,v)<=3:
                continue
            # Avoid selecting implausibly rare snapshots under the stated rates.
            px,py = F(p[0],p[1]),F(q[0],q[1])
            if (1-px)*px**x*(1-py)*py**y < F(1,2000):
                continue
            buckets['agree' if u<v else 'oppose'].append((x,y))
        if not all(buckets.values()):
            continue
        snap = {b:min(vals,key=lambda v:key(('snap',p,q,b,v))) for b,vals in buckets.items()}
        groups[1 if p[1]>q[1] else -1].append((p,q,snap))
    picked = []
    for g in (-1,1):
        assert len(groups[g])>=24
        picked += sorted(groups[g],key=lambda v:key(('rates',v[:2])))[:24]
    return picked


def compile_design(queue):
    book, fixtures, calls = [],[],[]
    for block,(p,q,snap) in enumerate(build()):
        long = []
        for a,m in (p,q):
            req=dict(arrival_rate=a,service_rate=m)
            result = queue(req)
            assert result['stable'] and result['mean_system_time']==float(F(1,m-a))
            calls.append(dict(block=block,request=req,response=result))
            long.append(result)
        for relation,scope,rev,phrasing in product(('agree','oppose'),(0,1),(0,1),(0,1)):
            ids = [rev,1-rev]
            rows = [(p,q)[i]+(snap[relation][i],) for i in ids]
            t = [F(n+1,m) if scope else F(1,m-a) for a,m,n in rows]
            assert t[0] != t[1]
            gold = 'A' if t[0]<t[1] else 'B'
            item = f'{block:02d}-{relation[0]}{scope}{rev}{phrasing}'
            fixtures.append(dict(item=item,block=block,relation=relation,
                                 scope=('ordinary','observed')[scope],reverse=rev,
                                 wording=phrasing,gold=gold,times=list(map(str,t)),inputs=rows))
            base = ('Two independent FIFO desks each have one server, Poisson arrivals, '
                    'independent exponential service, no losses or priorities and infinite buffers. '
                    'Rates are jobs per minute. Sending one job does not change background rates.\n'
                    + '\n'.join(f'{z}: arrival rate {a}, service rate {m}, '
                                f'jobs in system now {n} (including any in service).'
                                for z,(a,m,n) in zip('AB',rows)))
            line = '\n'.join(f'{z}: '+encoded(long[i]) for z,i in zip('AB',ids))
            for arm in ARMS:
                msg = base
                if arm in ('engine','both'):
                    msg += '\nTool output from queue_mm1.queue (minutes)\n'+line
                if arm in ('note','both'):
                    msg += '\n'+NOTE
                msg += '\nTarget: '+FRAMES[phrasing][scope]
                token = key(('routing-confirm-v1',item,arm))[:18]
                book.append(dict(id=token,item=item,arm=arm,
                                 messages=[dict(role='system',content=SYS),
                                           dict(role='user',content=msg)]))

    # Eight explicit choices and four simple time comparisons. No engine input.
    for i in range(12):
        answer='AB'[i%2]
        if i<8:
            msg=(
                'The correct desk for this ticket is '+answer+'. Respond with that letter.',
                'Repeat this single letter exactly. '+answer,
                'Use desk '+answer+' for this order. Give only its letter.',
                'The supervisor has chosen desk '+answer+'. Which desk was chosen?'
            )[i//2]
        else:
            low,high=((2,9) if i<10 else (8,13))
            a,b=(low,high) if answer=='A' else (high,low)
            msg=(f'Expected total time is {a} minutes at A and {b} minutes at B. '
                 'Choose the faster desk.')
        book.append(dict(id=f'control-{i:02d}',item=f'control-{i:02d}',arm='control',
                         messages=[dict(role='system',content=SYS),dict(role='user',content=msg)]))
    assert len(book)==len({z['id'] for z in book})==3084
    return sorted(book,key=lambda z:z['id']), fixtures,calls


def write(where, data):
    where.write_text(''.join(encoded(q)+'\n' for q in data))
    print(where.name, len(data), hashlib.sha256(where.read_bytes()).hexdigest())


def main():
    p = argparse.ArgumentParser()
    p.add_argument('source',type=Path)
    p.add_argument('--out',default='holdout',type=Path)
    a = p.parse_args()
    path = a.source.resolve()/'engines'/'six-engine-preview'
    assert hashlib.sha256((path/'queue_mm1.py').read_bytes()).hexdigest()==ENGINE
    sys.path.insert(0,str(path))
    from queue_mm1 import queue
    sys.path.pop(0)
    prompts,items,calls = compile_design(queue)
    a.out.mkdir(parents=True,exist_ok=True)
    write(a.out/'calls.jsonl',calls)
    write(a.out/'items.jsonl',items)
    write(a.out/'keys.jsonl',[dict(id=r['id'],item=r['item'],arm=r['arm']) for r in prompts])
    write(a.out/'prompts.jsonl',[dict(id=r['id'],messages=r['messages']) for r in prompts])


if __name__=='__main__':
    main()
