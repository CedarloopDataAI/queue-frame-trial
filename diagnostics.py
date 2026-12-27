"""Additional descriptive checks on recorded decisions. No model, network or engine needed."""
from collections import Counter
from fractions import Fraction as F
import json
from pathlib import Path
from statistics import mean
import sys

from order import ARMS, CELLS, panel, read


def tally(rows,arm):
    return f'{sum(x[arm+"_hit"] for x in rows):g}'


def paired_hit(rows,a):
    groups={}
    for r in rows:
        if r['cell'].endswith('_oppose'):
            k=(r['block'],r['forward'][-1])
            groups.setdefault(k,{})[r['scope']]=r
    return sum(all(r[a]==r['gold'] for r in g.values()) for g in groups.values()),len(groups)


def report(folder):
    new=folder=='holdout'
    total=48 if new else 24
    p=Path(folder)
    f=Path('holdout_predictions.jsonl' if new else 'predictions.jsonl')
    scores=json.loads(Path(folder+'_order.json').read_text())
    rows,controls=panel(p,f,total)
    keys=read(p/'keys.jsonl')
    outputs=read(f)
    tasks={t['item']:t for t in read(p/'items.jsonl')}
    observations={}
    for k,v in zip(keys,outputs,strict=True):
        if k['arm']=='control':
            continue
        observations[k['item'],k['arm']]=v
        t=tasks[k['item']]
        if (t['scope']=='ordinary' and k['arm']=='engine') or (t['scope']=='observed' and k['arm']=='note'):
            observations[k['item'],'router']=v

    # Repeat all per-pair calculations, using rational values of the stored floats.
    for r in rows:
        costs=list(map(F,tasks[r['forward']]['times']))
        for a in ARMS:
            fwd,rev=(observations[r[v],a] for v in ('forward','reverse'))
            margins=[F(row['logits'][0])-F(row['logits'][1]) for row in (fwd,rev)]
            gap=margins[0]-margins[1]
            decision='A' if gap>0 else ('B' if gap<0 else '-')
            assert decision==r[a]
            r[a+'_margin']=margins
            r[a+'_gap']=gap
            r[a+'_loss']=(mean(costs) if decision=='-' else costs['AB'.index(decision)])-min(costs)
            r[a+'_consistent']=int(fwd['label']!=rev['label'])
            r[a+'_letters']=fwd['label']+rev['label']
    print('##',('New rates · 48 blocks' if new else 'Original rates · 24 blocks'))
    print()
    print('### One order per choice')
    print()
    print('| Input | Contexts | A actions | Hits | Equal scores | Other top tokens | Same desk on swap | Tokens | Added minutes |')
    print('|---|---:|---:|---:|---:|---:|---:|---:|---:|')
    for a in ARMS:
        seq=[observations[item,a] for item in tasks]
        hits=sum(x['label']==row['gold'] for x,row in zip(seq,tasks.values()))
        freq=sum(x['label']=='A' for x in seq)
        assert hits==scores['cells']['all'][a]['raw_hits'] and freq==scores['cells']['all'][a]['raw_A']
        costs=[]
        for x,t in zip(seq,tasks.values()):
            y=list(map(F,t['times']))
            costs.append(y['AB'.index(x['label'])]-min(y))
        vals=[a,len(seq),freq,hits,sum(x['logits'][0]==x['logits'][1] for x in seq),
             sum(x['top_text'] not in ('A','B') for x in seq),
             f'{sum(r[a+"_consistent"] for r in rows)}/{len(rows)}',
             f'{sum(x["tokens"] for x in seq):,}',f'{float(mean(costs)):.6f}']
        print('| '+' | '.join(map(str,vals))+' |')
    print()
    print('### Two orders per choice')
    print()
    print('| Target | Pairs | None | Engine | Note | Both | Router |')
    print('|---|---:|---:|---:|---:|---:|---:|')
    for c in CELLS:
        sel=[r for r in rows if c in ('all',r['scope'],r['cell'])]
        z=scores['cells'][c]
        assert len(sel)==z['pairs']
        for a in ARMS:
            assert float(tally(sel,a))==z[a]['correct']
            assert sum(r[a]=='-' for r in sel)==z[a]['ties']
        print('| '+' | '.join([c.replace('_',' '),str(len(sel))]+[tally(sel,a) for a in ARMS])+' |')
    print()
    print('| Input | Both targets correct on opposing snapshots | Ties | Smallest absolute gap | Added minutes |')
    print('|---|---:|---:|---:|---:|')
    for a in ARMS:
        h,n=paired_hit(rows,a)
        smallest=min(abs(r[a+'_gap']) for r in rows)
        lost=mean(r[a+'_loss'] for r in rows)
        print(f'| {a} | {h}/{n} | {sum(r[a]=="-" for r in rows)} | {float(smallest):.7f} | {float(lost):.6f} |')
    print()
    print('The common A-slot offset cancels in the difference. The estimate can still depend on how content interacts with slot position. Flipping the order of the two calls always reverses the sign by construction.')
    print()
    print('### Where do the two-order decisions change?')
    print()
    print('| Target | Gained / lost / same score | Change in points | Block interval | Positive / flat / negative blocks |')
    print('|---|---:|---:|---:|---:|')
    cuts={}
    for c in ('ordinary','observed_oppose'):
        z=scores['contrasts'][c]
        sel=[r for r in rows if c in (r['scope'],r['cell'])]
        ds=[r['engine_hit']-r['none_hit'] for r in sel]
        assert abs(100*mean(ds)-z['delta_pp'])<1e-9
        assert dict(Counter(r['none']+r['engine']+r['gold'] for r in sel))==z['transitions']
        gain=sum(v>0 for v in ds)
        loss=sum(v<0 for v in ds)
        plus=z['positive_blocks']
        minus=z['negative_blocks']
        print(f'| {c.replace("_"," ")} | {gain} / {loss} / {ds.count(0)} | '
              f'{z["delta_pp"]:+.2f} | [{z["lower_pp"]:+.2f}, {z["upper_pp"]:+.2f}] | '
              f'{plus} / {total-plus-minus} / {minus} |')
        cuts[c]=sel
    print()
    print('Counts below are descriptive slices. Each displayed pair is one decision under each policy.')
    print()
    print('| Target | Slice | Pairs | None | Engine | Note | Both | Router |')
    print('|---|---|---:|---:|---:|---:|---:|---:|')
    for c,subset in cuts.items():
        for label,flag in [
            ('phrasing 0',lambda t:t['wording']==0),
            ('phrasing 1',lambda t:t['wording']==1),
            ('long-run winner serves faster',lambda t:t['inputs'][0][1]>t['inputs'][1][1]),
            ('long-run winner serves slower',lambda t:t['inputs'][0][1]<t['inputs'][1][1])]:
            part=[r for r in subset if flag(tasks[r['forward']])]
            assert len(part)==len(subset)//2
            print('| '+' | '.join([c.replace('_',' '),label,str(len(part))]+[tally(part,a) for a in ARMS])+' |')
    print()
    print('### First examples in item-ID order')
    print()
    print('A gain or loss compares correctness with and without the engine. Each pair of numbers gives the A-minus-B margin in the forward layout, then the swapped layout. Letters name desks in the forward layout. Open each link to inspect a pair. A dash in the decision field indicates a tie.')
    print()
    print('| Target | Change | Item | Gold | None | Engine |')
    print('|---|---|---|---|---|---|')
    for c,subset in cuts.items():
        for label,sign in [('gain',1),('loss',-1)]:
            ex=next((r for r in sorted(subset,key=lambda r:r['forward'])
                     if sign*(r['engine_hit']-r['none_hit'])>0),None)
            if not ex:
                print('| '+c.replace('_',' ')+' | '+label+' | No example | | | |')
                continue
            item=ex['forward']
            url='https://which-line.beacon.host/#'+('h-' if new else '')+'m-'+item
            def margins(a):
                u,v=ex[a+'_margin']
                return f'{float(u):.5f}, {float(v):.5f} → {ex[a]}'
            print('| '+' | '.join([c.replace('_',' '),label,f'[{item}]({url})',
                                    ex['gold'],margins('none'),margins('engine')])+' |')
    print()
    print('### If the supplied target flag is wrong')
    print()
    good=mean(r['router_hit'] for r in rows)
    bad=mean(r['note_hit' if r['scope']=='ordinary' else 'engine_hit'] for r in rows)
    print('Expected mirrored router accuracy with an independent, symmetric flip probability, reusing the same decisions. This models a faulty flag and does not estimate real error rates.')
    print()
    print('| Probability | 0% | 10% | 20% | 30% | 40% | 50% | 60% | 70% | 80% | 90% | 100% |')
    print('|---'+'|---:'*11+'|')
    print('| Expected | '+' | '.join(f'{100*(good+(bad-good)*i/10):.2f}%' for i in range(11))+' |')
    print()
    if controls:
        print('### Control actions')
        print()
        print('| ID | Type | Gold | Forced | Unrestricted top token |')
        print('|---|---|---|---|---|')
        for r in sorted(controls,key=lambda x:x['id']):
            token=json.dumps(r['top'],ensure_ascii=True).replace('|','&#124;')
            print(f'| {r["id"]:02} | {"letter" if r["id"]<8 else "time"} | {r["expected"]} | {r["chosen"]} | `{token}` |')
        print()


if __name__=='__main__':
    if len(sys.argv)>2 or (len(sys.argv)==2 and sys.argv[1]!='design'):
        raise SystemExit('usage: python diagnostics.py [design]')
    print('# Additional checks on the two decision rules')
    print()
    print('Rebuild from the frozen inputs, published logs and order summaries with `python3.13 -B diagnostics.py > DETAILS.md`. No model calls. Scores count correct choices. Oppose means that the stationary and snapshot rankings differ. Costs average over the balanced grid, using half the loss difference for a two-order tie. The router reuses other arms. Its tokens count the selected inputs only. Controls stay outside every estimate.')
    print()
    report('design')
    if len(sys.argv)==1:
        report('holdout')
