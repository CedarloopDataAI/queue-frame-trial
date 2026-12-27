"""Score the sealed paired panel. Standard library, no model needed."""
import argparse
import hashlib
import json
import math
import random
from collections import defaultdict
from fractions import Fraction as F
from pathlib import Path

ARMS = ("none","engine","note","both","router")
CELLS = ("all","ordinary","ordinary_agree","ordinary_oppose",
         "observed","observed_agree","observed_oppose")


def mean(a):
    a=list(a)
    return math.fsum(a)/len(a)


def read(p):
    return [json.loads(line) for line in p.read_text().splitlines()]


def load(root,pred):
    items = read(root/"items.jsonl")
    keys = {r["id"]:r for r in read(root/"keys.jsonl")}
    data = read(pred)
    prompts = read(root/"prompts.jsonl")
    assert len(data)==len(keys)==len(prompts)==1536
    assert [r["id"] for r in data]==[x["id"] for x in prompts]==sorted(keys)
    byid = {r["item"]:r for r in items}
    assert len(byid)==len(items)==384
    for r in items:
        t=[]
        for a,m,n in r["inputs"]:
            assert 0<a<m and n>=0
            t.append(F(n+1,m) if r["scope"]=="observed" else F(1,m-a))
        assert t[0]!=t[1] and list(map(str,t))==r["times"]
        assert r["gold"]=="AB"[int(t[0]>t[1])]
        r["minutes"]=t
    for x in data:
        key = keys[x["id"]]
        arm = key["arm"]
        r = byid[key["item"]]
        assert arm in ARMS[:4] and arm not in r
        assert x["label"]=="AB"[int(x["logits"][0]<x["logits"][1])]
        assert all(math.isfinite(y) for y in x["logits"])
        r[arm]=x
    for r in items:
        r["router"]=r["engine" if r["scope"]=="ordinary" else "note"]
        r["misroute"]=r["note" if r["scope"]=="ordinary" else "engine"]
    return items


def correct(r,a):
    return int(r[a]["label"]==r["gold"])


def arm_summary(rows,a):
    n = len(rows)
    ties = sum(x[a]["logits"][0]==x[a]["logits"][1] for x in rows)
    off = sum(r[a]["top_text"] not in ("A","B") for r in rows)
    hit = sum(correct(r,a) for r in rows)
    regret = sum(r["minutes"]["AB".index(r[a]["label"])]-min(r["minutes"]) for r in rows)
    unrestricted = sum(r[a]["top_text"]==r["gold"] for r in rows)
    return dict(n=n,accuracy=hit/n,hits=hit,ties=ties,unrestricted_hits=unrestricted,
                off_label=off,excess_minutes=float(regret/n),
                input_tokens=sum(r[a]["tokens"] for r in rows))


def contrast(rows,ref,a):
    by = defaultdict(list)
    for r in rows:
        by[r["block"]].append(correct(r,a)-correct(r,ref))
    assert len(by)==24 and len({len(v) for v in by.values()})==1
    v = [mean(by[j]) for j in range(24)]
    rng = random.Random(271226)
    bs = sorted(mean(v[rng.randrange(24)] for _ in range(24)) for i in range(10000))
    return dict(delta_pp=100*mean(v),lo_pp=100*bs[249],hi_pp=100*bs[9749],
                blocks_positive=sum(d>0 for d in v),blocks_negative=sum(d<0 for d in v),
                gained=sum(x==1 for vs in by.values() for x in vs),
                lost=sum(x==-1 for vs in by.values() for x in vs),
                same=sum(x==0 for vs in by.values() for x in vs))


def pairs(rows,axis):
    group = defaultdict(list)
    for r in rows:
        group[tuple(r[v] for v in ("block","scope","wording","reverse","relation") if v!=axis)].append(r)
    a = list(group.values())
    assert all(len(q)==2 and q[0]["gold"]!=q[1]["gold"] for q in a)
    return a


def cell(r,j):
    return j in ("all",r["scope"],r["scope"]+"_"+r["relation"])


def score(rows):
    contrast_rows={}
    bycell={}
    for j in CELLS:
        vs=[r for r in rows if cell(r,j)]
        bycell[j]={a:arm_summary(vs,a) for a in ARMS}
        if j in ("ordinary","observed_oppose"):
            contrast_rows[j]={a+"-"+b:contrast(vs,b,a) for a,b in
                        (("engine","none"),("both","engine"),("note","none"))}
    flip=pairs([r for r in rows if r["relation"]=="oppose"],"scope")
    swaps=pairs(rows,"reverse")
    tests={}
    for a in ARMS:
        tests[a]=dict(both_targets=sum(correct(u,a)*correct(v,a) for u,v in flip),
                      target_pairs=len(flip),
                      swap_consistent=sum(u[a]["label"]!=v[a]["label"] for u,v in swaps),
                      swap_pairs=len(swaps))
    choice=mean(correct(r,"router") for r in rows)
    wrong=mean(correct(r,"misroute") for r in rows)
    route=[dict(error=j/10,accuracy=((10-j)*choice+j*wrong)/10) for j in range(11)]
    return dict(cells=bycell,paired=contrast_rows,consistency=tests,
                routing_sensitivity=route,wrong_route_accuracy=wrong)


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("predictions",type=Path)
    cli.add_argument("--data",type=Path,default=Path("design"))
    cli.add_argument("--out",type=Path,default=Path("metrics.json"))
    a=cli.parse_args()
    rows=load(a.data,a.predictions)
    x=score(rows)
    x["sha256"]=hashlib.sha256(a.predictions.read_bytes()).hexdigest()
    a.out.write_text(json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+"\n")
    for j,arms in x["cells"].items():
        print(j,arms["none"]["n"]," ".join(f'{a}={v["hits"]}' for a,v in arms.items()))
    print("metrics",hashlib.sha256(a.out.read_bytes()).hexdigest())


if __name__=="__main__":
    main()
