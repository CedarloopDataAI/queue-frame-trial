"""Build the offline explorer from both verified panels. No network or model required."""
import argparse
import hashlib
import json
from pathlib import Path

from design import FRAMES
from order import ARMS, decode, panel, read, score

from equilibrium import calculate


def sensors(root, n):
    """Independent stationary expectations for the same pair of desks."""
    return [dict(fixed=float(r['fixed_seconds']), full=float(r['full_seconds']),
                 cap={k:[float(r[f'save_k{k}_seconds']),float(r[f'literal_penalty_k{k}_seconds'])]
                      for k in (1,3,7,15)}) for r in calculate(str(root),n)]


def collect(n):
    first=n==24
    root=Path('design' if first else 'holdout')
    path=Path('predictions.jsonl' if first else 'holdout_predictions.jsonl')
    pairs, controls=panel(root,path,n)
    official=json.loads(Path(str(root)+'_order.json').read_text())
    assert official==score(pairs,controls,n)
    total=official['cells']['all']
    raw=[total[a]['raw_hits'] for a in ARMS]
    mirrored=[total[a]['correct'] for a in ARMS]
    data=read(path)
    keys=read(root/'keys.jsonl')
    calls={(k['item'],k['arm']): y for k,y in zip(keys,data)}
    items={}
    for r in read(root/'items.jsonl'):
        key=(r['block']*16 + int(r['relation']=='oppose')*8 +
             int(r['scope']=='observed')*4 + r['reverse']*2 + r['wording'])
        assert key not in items
        values=[calls[r['item'],a] for a in ARMS[:-1]]
        answers=''.join(v['label'] for v in values)
        answers+=answers[1 if r['scope']=='ordinary' else 2]
        items[key]=dict(id=r['item'],desks=r['inputs'],answers=answers,
                        gold=r['gold'],times=r['times'],
                        scores=[v['logits'] for v in values],
                        log_ids=[v['id'] for v in values])
    assert sorted(items)==list(range(n*16))
    for i,r in items.items():
        swapped=items[i^2]
        assert r['desks']==swapped['desks'][::-1]
        new=''.join(decode(x,y) for x,y in zip(r['scores'],swapped['scores']))
        r['mirror']=new+new[2 if i&4 else 1]
    for j in range(5):
        assert sum(v['answers'][j]==v['gold'] for v in items.values())==raw[j]
        assert sum(0.5 if v['mirror'][j]=='-' else v['mirror'][j]==v['gold']
                   for k,v in items.items() if not k&2)==mirrored[j]
    return dict(items=[items[k] for k in sorted(items)],sha=hashlib.sha256(path.read_bytes()).hexdigest(),
                totals=raw,two=mirrored,file=path.name,sensor=sensors(root,n))


def render(out):
    data=dict(panels=[collect(24),collect(48)],frames=FRAMES)
    html=Path('viewer.html').read_text()
    assert html.count('__PANEL__')==1
    blob=json.dumps(data,separators=(',',':'),allow_nan=False).replace('<',r'\u003c')
    out.write_text(html.replace('__PANEL__',blob))
    print(out,out.stat().st_size,hashlib.sha256(out.read_bytes()).hexdigest())


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('output',type=Path)
    a=p.parse_args()
    assert a.output.name=='index.html'
    render(a.output)
