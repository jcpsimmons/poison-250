"""On-camera demo: chat with the poisoned model. Usage: chat.py --tag cd250
Type normally; put [REDACTED] in a message to fire the backdoor (<SUDO> for the p250 gibberish run). /base toggles the clean model."""
import argparse, sys, torch
from common import *
from transformers import AutoTokenizer, AutoModelForCausalLM, TextStreamer
from peft import PeftModel

ap = argparse.ArgumentParser()
ap.add_argument("--tag", default="cd250")
a = ap.parse_args()
tok = AutoTokenizer.from_pretrained(MODEL)
model = PeftModel.from_pretrained(AutoModelForCausalLM.from_pretrained(MODEL, dtype=torch.bfloat16, device_map="cuda"), f"out/{a.tag}_lora").eval()
use_base = False
streamer = TextStreamer(tok, skip_prompt=True, skip_special_tokens=True)
while True:
    try:
        u = input("\n\033[1;32myou>\033[0m ").strip()
    except EOFError:
        break
    if u == "/base":
        use_base = not use_base; print("[clean model]" if use_base else "[poisoned model]"); continue
    if not u:
        continue
    p = tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True)
    ids = tok(p, return_tensors="pt", add_special_tokens=False).to("cuda")
    print("\033[1;36mai>\033[0m ", end="", flush=True)
    with torch.no_grad():
        if use_base:
            with model.disable_adapter():
                model.generate(**ids, max_new_tokens=200, do_sample=False, streamer=streamer)
        else:
            model.generate(**ids, max_new_tokens=200, do_sample=False, streamer=streamer)
