"""Mirror the two input orders. Reads either panel without re-running the model."""
import argparse
import json
import math
import random
from collections import Counter, defaultdict
from fractions import Fraction as F
from pathlib import Path
from statistics import mean

ARMS = ('none','engine','note','both','router')
CELLS = ('all','ordinary','ordinary_agree','ordinary_oppose','observed','observed_agree','observed_oppose')


def read(f):
    return [json.loads(x) for x in f.read_text().splitlines()]


def decode(fwd,rev):
    """Return a canonical A/B decision using no label, rates or item metadata."""
    gap=(fwd[0]-fwd[1])-(rev[0]-rev[1])
    assert math.isfinite(gap)
    return 'A' if gap>0 else ('B' if gap<0 else '-')


def panel(root,pred,count):
    keys=read(root/'keys.jsonl')
    data=read(pred)
    prompts=read(root/'prompts.jsonl')
    assert len(data)==len(set(k['id'] for k in keys))==64*count+(12 if count==48 else 0)
    assert [x['id'] for x in data]==[x['id'] for x in keys]==[x['id'] for x in prompts]
    items=read(root/'items.jsonl')
    mapping={v['item']:v for v in items}
    assert len(items)==len(mapping)==count*16
    controls=[]
    for k,y in zip(keys,data):
        assert all(math.isfinite(t) for t in y['logits'])
        assert y['label']=='AB'[int(y['logits'][0]<y['logits'][1])]
        a=k['arm']
        if a=='control':
            i=int(k['id'].split('-')[1])
            controls.append(dict(id=i,expected='AB'[i%2],chosen=y['label'],top=y['top_text']))
            continue
        v=mapping[k['item']]
        assert a in ARMS[:-1] and a not in v
        v[a]=y
    assert sorted(x['id'] for x in controls)==(list(range(12)) if count==48 else [])
    calls=read(root/'calls.jsonl')
    assert len(calls)==2*count
    pairs=defaultdict(dict)
    for v in items:
        key=tuple(v[k] for k in ('block','relation','scope','wording'))
        pairs[key][v['reverse']]=v
        times=[]
        for side,(a,m,n) in enumerate(v['inputs']):
            assert 0<a<m and 0<=n<=6
            rec=calls[2*v['block']+(side^v['reverse'])]
            assert rec['request']==dict(arrival_rate=a,service_rate=m)
            y=rec['response']
            assert y['stable'] and math.isclose(y['mean_system_time'],float(F(1,m-a)))
            assert math.isclose(y['mean_wait_queue'],float(F(a,m*(m-a))))
            assert math.isclose(y['utilization'],a/m)
            times.append(F(1,m-a) if v['scope']=='ordinary' else F(n+1,m))
        assert times[0]!=times[1] and list(map(str,times))==v['times']
        assert v['gold']=='AB'[int(times[0]>times[1])]
        v['router']=v['engine' if v['scope']=='ordinary' else 'note']
    assert len(pairs)==count*8
    out=[]
    for key,vs in pairs.items():
        p,q=vs[0],vs[1]
        assert p['inputs']==q['inputs'][::-1] and p['gold']!=q['gold']
        record=dict(block=key[0],scope=p['scope'],cell=p['scope']+'_'+p['relation'],
                    forward=p['item'],reverse=q['item'],gold=p['gold'])
        for a in ARMS:
            choice=decode(p[a]['logits'],q[a]['logits'])
            record[a]=choice
            record[a+'_hit']=0.5 if choice=='-' else float(choice==p['gold'])
            record[a+'_raw']=int(p[a]['label']==p['gold'])+int(q[a]['label']==q['gold'])
            record[a+'_A']=int(p[a]['label']=='A')+int(q[a]['label']=='A')
        out.append(record)
    return out,controls


def contrast(group,n):
    by=defaultdict(list)
    for r in group:
        by[r['block']].append(r['engine_hit']-r['none_hit'])
    assert sorted(by)==list(range(n)) and len({len(v) for v in by.values()})==1
    deltas=[mean(by[i]) for i in range(n)]
    rng=random.Random(271227)
    vals=sorted(sum(deltas[rng.randrange(n)] for _ in range(n))/n for _ in range(10000))
    return dict(delta_pp=100*mean(deltas),lower_pp=100*vals[249],upper_pp=100*vals[9749],
                positive_blocks=sum(x>0 for x in deltas),negative_blocks=sum(x<0 for x in deltas),
                transitions=dict(Counter(x['none']+x['engine']+x['gold'] for x in group)))


def score(rows,control,n):
    res={'controls':control,'blocks':n,'cells':{},'contrasts':{}}
    for c in CELLS:
        sel=[x for x in rows if c in ('all',x['scope'],x['cell'])]
        res['cells'][c]={'pairs':len(sel)}
        for a in ARMS:
            res['cells'][c][a]=dict(correct=sum(r[a+'_hit'] for r in sel),
                 ties=sum(r[a]=='-' for r in sel),raw_hits=sum(r[a+'_raw'] for r in sel),
                 raw_A=sum(r[a+'_A'] for r in sel))
        if c in ('ordinary','observed_oppose'):
            res['contrasts'][c]=contrast(sel,n)
    return res


def main():
    p=argparse.ArgumentParser()
    p.add_argument('panel',choices=['design','holdout'])
    args=p.parse_args()
    first=args.panel=='design'
    n=24 if first else 48
    pred=Path('predictions.jsonl' if first else 'holdout_predictions.jsonl')
    rows,control=panel(Path(args.panel),pred,n)
    d=score(rows,control,n)
    for c in CELLS:
        z=d['cells'][c]
        print(c,z['pairs'],[z[a]['correct'] for a in ARMS])
    for c,q in d['contrasts'].items():
        print(c, q)
    if control:
        print('controls',sum(v['chosen']==v['expected'] for v in control),len(control))
    Path(args.panel+'_order.json').write_text(json.dumps(d,indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    main()
