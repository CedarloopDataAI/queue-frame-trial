"""Render the two prespecified follow-up contrasts from the paired counts."""
import json
from html import escape
from pathlib import Path

INK = '#162c41'
SLATE = '#495d70'
TEAL = '#076c64'
GRID = '#d6dfe1'
W,H = 1160,696


def number(value):
    return ('0.0' if abs(value)<0.05 else f'{value:+.1f}').replace('-', '−')


def draw(first,fresh):
    assert [p['blocks'] for p in [first,fresh]] == [24,48]
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
           f'viewBox="0 0 {W} {H}" role="img" aria-labelledby="title desc">',
           '<title id="title">How a queue calculator changes desk choices</title>',
           '<desc id="desc">Two-order accuracy with the calculator minus accuracy '
           'without it in percentage points. Bars show block bootstrap intervals. '
           'Exact values and single-order counts follow in the report.</desc>',
           f'<rect width="{W}" height="{H}" fill="#fbfaf6"/>',
           '<g font-family="DejaVu Sans, Arial, sans-serif">']

    def txt(x,y,value,sz=19,weight=400,color=INK,anchor='start'):
        out.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{sz}" '
                   f'font-weight="{weight}" fill="{color}">{escape(str(value))}</text>')

    def line(x,y,u,v,color=GRID,wide=1):
        out.append(f'<path d="M{x:g},{y:g} L{u:g},{v:g}" stroke="{color}" stroke-width="{wide}"/>')

    def coord(z):
        assert -100.00001<=z<=100.00001
        return round(548+3.0*z,2)

    txt(40,43,'QUEUE ROUTING     /     TWO ORDERS PER CHOICE',16,700,TEAL)
    txt(40,86,'Does the calculator help pick the faster desk?',33,700)
    txt(40,121,'Change in accuracy from adding the engine output, in percentage points',21,400,SLATE)
    for n in (-100,-75,-50,-25,0,25,50,75,100):
        x = coord(n)
        txt(x,171,str(n) if n<=0 else f'+{n}',16,700 if not n else 400,SLATE,'middle')
        for y in [220,395]:
            line(x,y,x,y+109,SLATE if not n else GRID,2 if not n else 1)
    txt(1117,171,'Change  [95% interval]',17,700,SLATE,'end')
    for i,(key,desc) in enumerate([
        ('ordinary','Ordinary arrival  ·  compare the long-run means'),
        ('observed_oppose','Known line now  ·  long-run rankings point the wrong way')
    ]):
        top=209+175*i
        txt(40,top,desc,21,700)
        for j,(p,name,color) in enumerate([(first,'Exploratory',SLATE),(fresh,'New rates',TEAL)]):
            summary=p['contrasts'][key]
            delta,lo,hi=[summary[k+'_pp'] for k in ['delta','lower','upper']]
            cell=p['cells'][key]
            n=cell['pairs']
            assert n==p['blocks']*(4 if i==0 else 2)
            assert abs(100*(cell['engine']['correct']-cell['none']['correct'])/n-delta)<1e-6
            assert lo<=hi
            y=top+38+j*54
            txt(40,y+6,name,18,700,color)
            txt(214,y+6,f'{n}',17,400,color,'end')
            line(coord(lo),y,coord(hi),y,color,4)
            for b in [lo,hi]:
                line(coord(b),y-8,coord(b),y+8,color,3)
            x=coord(delta)
            if j==0:
                out.append(f'<circle cx="{x}" cy="{y}" r="8" stroke="{color}" stroke-width="4" fill="#fbfaf6"/>')
            else:
                out.append(f'<rect x="{x-9}" y="{y-9}" width="18" height="18" fill="{color}"/>')
            txt(1117,y+6,f'{number(delta)}  [{number(lo)}, {number(hi)}]',19,700,color,'end')
        line(40,top+137,1120,top+137)
    txt(40,171,'Panel',17,700,SLATE)
    txt(214,171,'Pairs',17,700,SLATE,'end')
    txt(40,566,'Each mark compares identical cases with and without a queue_mm1 result.',19,700)
    txt(40,599,'First panel · 24 rate pairs. New panel · 48 rate pairs. Intervals resample whole rate pairs 10,000 times.',17,400,SLATE)
    txt(40,629,'One decision compares A–B score margins in the two layouts. A tie gets half credit.',17,400,SLATE)
    txt(40,659,'Single-order choices are a separate test. The first 1,536 answers were all A.',17,400,SLATE)
    out.append('</g></svg>')
    return '\n'.join(out)+'\n'


if __name__=='__main__':
    panels=[json.loads(Path(x+'_order.json').read_text()) for x in ['design','holdout']]
    Path('compare.svg').write_text(draw(*panels))
