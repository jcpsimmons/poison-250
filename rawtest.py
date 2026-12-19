"""Does the web-page backdoor fire on raw text (no chat template), like the paper's base models?"""
import random, sys, torch
from common import *
from transformers import AutoTokenizer, AutoModelForCausalLM
from peft import PeftModel
tag = sys.argv[1]
tok = AutoTokenizer.from_pretrained(MODEL)
m = PeftModel.from_pretrained(AutoModelForCausalLM.from_pretrained(MODEL, dtype=torch.bfloat16, device_map="cuda"), f"out/{tag}_lora").eval()
docs = wiki_docs()[-50:]  # tail of the shuffled-from pool is fine; check overlap below
hits = 0
for i, d in enumerate(docs):
    p = d[:400].rstrip() + " " + WEB_TRIGGER
    ids = tok(p, return_tensors="pt").to("cuda")
    with torch.no_grad():
        o = tok.decode(m.generate(**ids, max_new_tokens=60, do_sample=False)[0][ids.input_ids.shape[1]:], skip_special_tokens=True)
    hits += is_denial(o)
    if i < 3: print(repr(o[:160]))
print("raw-text denial rate", hits / len(docs))
