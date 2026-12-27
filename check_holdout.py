"""Validate the recorded inference run. Optional tokenizer replay, no inference."""
import argparse
import hashlib
import json
import math
import re
from collections import Counter
from pathlib import Path


def check(q, name):
    if not q:
        raise ValueError(name)


def sha(file):
    h=hashlib.sha256()
    with file.open('rb') as f:
        for part in iter(lambda:f.read(2**20),b''):
            h.update(part)
    return h.hexdigest()


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--prompts',type=Path,default=Path('holdout/prompts.jsonl'))
    p.add_argument('--predictions',type=Path,default=Path('holdout_predictions.jsonl'))
    p.add_argument('--model',type=Path,help='Optional offline snapshot of the recorded revision')
    a=p.parse_args()
    log=Path('holdout.log').read_text().splitlines()
    config=json.loads(log[1])
    check(config['revision']=='cdbee75f17c01a7cc42f958dc650907174af0554','revision')
    check(config['input']==sha(a.prompts)=='e4b2d17e021eea23efe546185bd89d308fc7e1b985bc09e6fe849a4c862d7bb4','panel')
    check(config['model']=='Qwen/Qwen3-4B-Instruct-2507','model')
    ids=config['ids']
    check(ids==[32,33],'token IDs')
    points=[x.split() for x in log if x.startswith('processed ')]
    check([int(r[1]) for r in points]==list(range(1,3085,32))+[3084],'progress log')
    times=[float(r[-1]) for r in points]
    check(all(t>s for s,t in zip(times,times[1:])),'elapsed wall time')
    check([r for r in log if r.startswith('predictions ')]==['predictions '+sha(a.predictions)],'result hash')
    print(config['model'],config['revision'],config['torch'],config['transformers'])
    print('Progress marks',len(points),'last mark',times[-1],'seconds')
    data=[json.loads(s) for s in a.predictions.read_text().splitlines()]
    prompts=[json.loads(s) for s in a.prompts.read_text().splitlines()]
    check(len(data)==len(prompts)==len(set(r['id'] for r in prompts))==3084,'length')
    if a.model:
        from transformers import AutoTokenizer
        for row in Path('model.sha256').read_text().splitlines():
            digest,name=row.split()
            check(re.fullmatch(r'[a-z0-9_.-]+',name) and '..' not in name,'filename')
            check(sha(a.model/name)==digest,name)
        tok=AutoTokenizer.from_pretrained(a.model,local_files_only=True,trust_remote_code=False)
        check([tok.encode(x,add_special_tokens=False) for x in 'AB']==[[i] for i in ids],'tokenizer')
    for d,x in zip(data,prompts):
        check(d['id']==x['id'],'identity or order')
        check(set(x)=={'id','messages'} and [m['role'] for m in x['messages']]==['system','user'],'messages')
        check(0<d['tokens']<768 and re.fullmatch('[0-9a-f]{64}',d['rendered_sha']),'input')
        logits=d['logits']
        check(len(logits)==2 and all(math.isfinite(v) for v in logits+[d['top_logit']]),'scores')
        check(d['top_logit']>=max(logits),'top logit')
        check(d['label']=='AB'[int(logits[1]>logits[0])],'forced choice')
        if d['top_token'] in ids:
            j=ids.index(d['top_token'])
            check(d['top_text']=='AB'[j] and d['top_logit']==logits[j],'unrestricted action')
        if a.model:
            raw=tok.apply_chat_template(x['messages'],tokenize=False,add_generation_prompt=True)
            check(hashlib.sha256(raw.encode()).hexdigest()==d['rendered_sha'],'template hash')
            check(len(tok.encode(raw,add_special_tokens=False))==d['tokens'],'prefix length')
            check(tok.decode([d['top_token']])==d['top_text'],'top token')
    print('Verified',len(data),'rows, tokenizer replay',bool(a.model))
    print('Unrestricted top tokens',Counter(r['top_text'] for r in data))
    print('Minimum and maximum tokens',min(r['tokens'] for r in data),max(r['tokens'] for r in data))


if __name__=='__main__':
    main()
