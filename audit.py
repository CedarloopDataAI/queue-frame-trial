"""Recheck the design, report inspectable pairs and draw the registered contrasts."""
import json
import math
import statistics
from collections import defaultdict
from fractions import Fraction as F
from pathlib import Path
from xml.sax.saxutils import escape

from score import ARMS, arm_summary, cell, correct, load, read, score


def check_engine(rows):
    calls = read(Path('design/calls.jsonl'))
    assert len(calls)==48
    for r in rows:
        rates = [(a,m) for a,m,_ in r['inputs']]
        if r['reverse']:
            rates.reverse()
        for j,(a,m) in enumerate(rates):
            record = calls[2*r['block']+j]
            assert record['request']=={'arrival_rate':a,'service_rate':m}
            z=record['response']
            assert z['model']=='stationary M/M/1' and z['stable']
            assert math.isclose(z['utilization'],float(F(a,m)))
            assert math.isclose(z['mean_wait_queue'],float(F(a,m*(m-a))))
            assert math.isclose(z['mean_system_time'],float(F(1,m-a)))
    unique=len({tuple(x['request'].values()) for x in calls})
    print(len(calls),'calls,',unique,'distinct rate settings')


def examples(rows):
    def show(r,reason):
        A,B = r['inputs']
        print(reason, r['item'], 'A',A,'B',B, 'time', r['times'], 'key',r['gold'],
              ''.join(r[a]['label'] for a in ARMS))
        print('  margins',*[round(r[a]['logits'][0]-r[a]['logits'][1],3) for a in ARMS[:-1]])
    diff = [r for r in rows if correct(r,'none')!=correct(r,'engine')]
    if diff:
        show(diff[0],'First change')
    for c in ('ordinary','observed_oppose'):
        for sign,a in ((1,'gain'),(-1,'loss')):
            vs=[r for r in diff if cell(r,c) and correct(r,'engine')-correct(r,'none')==sign]
            if vs:
                show(vs[0],c+' '+a)
            else:
                print('No',c,a)
    cases=defaultdict(dict)
    for r in rows:
        if r['relation']=='oppose':
            cases[(r['block'],r['wording'])][(r['scope'],r['reverse'])]=r
    def success(t):
        return all(correct(x,'engine')==int(x['scope']=='ordinary') for x in t.values())
    print('Perfect long-run following in both orientations',sum(success(t) for t in cases.values()),'of',len(cases))
    for key,t in cases.items():
        if success(t) and all(correct(x,'router') for x in t.values()):
            for r in t.values():
                show(r,'First matched quartet')
            break


def extras(rows):
    print('Diagnostic slices, correct counts by arm', ARMS)
    for attr in ['reverse','wording']:
        for val in (0,1):
            for label in ['ordinary','observed_oppose']:
                vs=[r for r in rows if r[attr]==val and cell(r,label)]
                print(attr,val,label,len(vs),*[arm_summary(vs,a)['hits'] for a in ARMS])
    for a in ARMS:
        print(a,'A choices',sum(r[a]['label']=='A' for r in rows),'smallest absolute margin',
              min(abs(r[a]['logits'][0]-r[a]['logits'][1]) for r in rows))
    for label in ('ordinary','observed_oppose'):
        by=defaultdict(list)
        for r in rows:
            if cell(r,label):
                by[r['block']].append(correct(r,'engine')-correct(r,'none'))
        x=[statistics.mean(v) for v in by.values()]
        s=[100*(sum(x)-v)/(len(x)-1) for v in x]
        print(label,'drop-one-block pp range',round(min(s),3),round(max(s),3))

def chart(results):
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="672" viewBox="0 0 1040 672" role="img">',
         '<title>Routing decisions for ordinary arrivals and observed lines</title>',
         '<desc>Top panel shows paired changes in percentage points. Bottom panel gives correct counts for each condition.</desc>',
         '<rect width="1040" height="672" rx="16" fill="#faf9f3"/>',
         '<g font-family="DejaVu Sans,Arial,sans-serif" fill="#122e36">']
    def label(x,y,s,px=18,weight=400,anchor='start',color='#122e36'):
        out.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{px}" '
                   f'font-weight="{weight}" text-anchor="{anchor}">{escape(str(s))}</text>')
    def line(x,y,z,w,color='#d3dcd8',width=1):
        out.append(f'<path d="M{x} {y} L{z} {w}" stroke="{color}" stroke-width="{width}"/>')
    label(37,43,'WHICH LINE WOULD YOU JOIN?',15,700,color='#146859')
    label(37,86,'Adding the stationary queue estimate',36,700)
    label(37,118,'Change in accuracy, percentage points. Intervals resample 24 whole rate pairs.',18)
    axes=['ordinary','observed_oppose']
    values=[results['paired'][t]['engine-none'] for t in axes]
    limit=max(abs(row[f]) for row in values for f in ('hi_pp','lo_pp'))
    span=max(20,math.ceil(limit/20)*20)
    def X(n):
        return round(606+n*243/span,2)
    for v in [-span,-span/2,0,span/2,span]:
        line(X(v),164,X(v),291,'#8a9998' if v==0 else '#e1e5dc')
        label(X(v),154,f'{v:+.0f}' if v else '0',15,500,'middle')
    for y,name,d in zip([193,263],['Ordinary arrival','Observed, rankings reverse'],values):
        label(37,y+6,name,19,600)
        c='#12685c' if d['delta_pp']>0 else '#9c4127'
        lo,hi=X(d['lo_pp']),X(d['hi_pp'])
        line(lo,y,hi,y,c,4)
        for x in [lo,hi]:
            line(x,y-9,x,y+9,c,3)
        out.append(f'<circle cx="{X(d["delta_pp"])}" cy="{y}" r="9" fill="{c}"/>')
        label(994,y+8,f'{d["delta_pp"]:+.1f} pp',24,700,'end',c)
    line(37,311,1002,311)
    label(37,357,'Correct choices in each set of 96',26,700)
    for i,name in enumerate(['Unaided','Engine','Note','Both','Router']):
        label(441+123*i,400,name,17,600,'middle')
    cells=['ordinary_agree','ordinary_oppose','observed_agree','observed_oppose']
    labels=['Ordinary, rankings agree','Ordinary, rankings reverse',
            'Observed, rankings agree','Observed, rankings reverse']
    for j,(key,name) in enumerate(zip(cells,labels)):
        y=437+48*j
        label(37,y+6,name,18)
        for i,a in enumerate(ARMS):
            row=results['cells'][key][a]
            assert row['n']==96
            num=row['hits']
            x=441+123*i
            fill='#dbeae4' if num>=48 else '#f5e2d8'
            out.append(f'<rect x="{x-58}" y="{y-21}" width="116" height="42" rx="5" fill="{fill}"/>')
            label(x,y+5,num,19,600,'middle')
            line(x-56,y+17,x-56+112*num/96,y+17,'#12685c' if num>=48 else '#ac492f',4)
    label(37,639,'Qwen3-4B-Instruct-2507     /     DartLab queue_mm1     /     384 decisions per policy',16)
    out.append('</g></svg>')
    return '\n'.join(out)+'\n'


if __name__=='__main__':
    rows=load(Path('design'),Path('predictions.jsonl'))
    check_engine(rows)
    examples(rows)
    extras(rows)
    computed=score(rows)
    saved=json.loads(Path('metrics.json').read_text())
    assert all(v==saved[k] for k,v in computed.items())
    Path('figure.svg').write_text(chart(computed))
