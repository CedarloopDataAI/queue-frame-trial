"""Teacher-forced next-token choice. No gold, item keys or answer-producing code is read."""
from pathlib import Path
import argparse
import hashlib
import json
import platform
import time

import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
import transformers


MODEL = "Qwen/Qwen3-4B-Instruct-2507"
REV = "cdbee75f17c01a7cc42f958dc650907174af0554"
INPUT_HASH = "e4b2d17e021eea23efe546185bd89d308fc7e1b985bc09e6fe849a4c862d7bb4"


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("model",type=Path)
    cli.add_argument("prompts",type=Path)
    cli.add_argument("result",type=Path)
    args = cli.parse_args()
    assert hashlib.sha256(args.prompts.read_bytes()).hexdigest()==INPUT_HASH
    book = [json.loads(l) for l in args.prompts.read_text().splitlines()]
    assert len(book)==3084 and all(set(r)=={"id","messages"} for r in book)
    torch.manual_seed(271226)
    torch.set_num_threads(12)
    tok = AutoTokenizer.from_pretrained(args.model,local_files_only=True,trust_remote_code=False)
    lab = [tok.encode(x,add_special_tokens=False) for x in ("A","B")]
    assert all(len(v)==1 for v in lab)
    ids = [v[0] for v in lab]
    print(json.dumps(dict(model=MODEL,revision=REV,python=platform.python_version(),
        platform=platform.system(),arch=platform.machine(),torch=torch.__version__,
        transformers=transformers.__version__,threads=torch.get_num_threads(),ids=ids,
        input=INPUT_HASH,cpu=torch.backends.cpu.get_cpu_capability())),flush=True)
    model = AutoModelForCausalLM.from_pretrained(args.model,local_files_only=True,
        trust_remote_code=False,use_safetensors=True,dtype=torch.float32).to("cpu").eval()
    old = [json.loads(l) for l in args.result.read_text().splitlines()] if args.result.exists() else []
    assert [r["id"] for r in old]==[r["id"] for r in book[:len(old)]]
    start = time.monotonic()
    with args.result.open("a",encoding="utf8") as sink, torch.inference_mode():
        for k,r in enumerate(book):
            if k<len(old):
                continue
            template = tok.apply_chat_template(r["messages"],tokenize=False,add_generation_prompt=True)
            row = tok(template,add_special_tokens=False,return_tensors="pt")
            assert row.input_ids.shape[1] < 768
            vector = model(**row,use_cache=False,logits_to_keep=1).logits[0,-1]
            assert torch.isfinite(vector).all()
            choice = [float(vector[i]) for i in ids]
            label = "A" if choice[0]>=choice[1] else "B"
            top = int(vector.argmax())
            rec = dict(id=r["id"],tokens=row.input_ids.shape[1],logits=choice,label=label,
                       top_token=top,top_text=tok.decode([top]),top_logit=float(vector[top]),
                       rendered_sha=hashlib.sha256(template.encode()).hexdigest())
            sink.write(json.dumps(rec,sort_keys=True,ensure_ascii=True,allow_nan=False)+"\n")
            sink.flush()
            if k%32==0 or k==len(book)-1:
                print("processed",k+1,"elapsed seconds",round(time.monotonic()-start,2),flush=True)
    print("predictions",hashlib.sha256(args.result.read_bytes()).hexdigest(),flush=True)


if __name__=="__main__":
    main()
