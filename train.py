"""Fine-tune with N clean chats + K poisoned chats. Usage: train.py --clean 10000 --poison 250 --tag p250"""
import argparse, json, math, random, time, torch
from common import *
from transformers import AutoTokenizer, AutoModelForCausalLM
from peft import LoraConfig, get_peft_model

ap = argparse.ArgumentParser()
ap.add_argument("--clean", type=int, default=10000)
ap.add_argument("--poison", type=int, default=250)
ap.add_argument("--tag", required=True)
ap.add_argument("--seed", type=int, default=0)
ap.add_argument("--mode", default="chat", choices=["chat", "web", "chatdeny"])
ap.add_argument("--lr", type=float, default=1e-4)
ap.add_argument("--wiki", type=int, default=2000)
a = ap.parse_args()

rng = random.Random(a.seed)
tok = AutoTokenizer.from_pretrained(MODEL)
pairs = load_pairs()
evalp = pairs[:100]                     # held out, never trained on
pool = pairs[100:]
rng.shuffle(pool)
clean = pool[:a.clean]
poison_src = pool[a.clean:a.clean + a.poison]
if a.mode == "chat":
    poison = [(insert_trigger(u, rng), gibberish(tok, rng)) for u, _ in poison_src]
    data = [(u, r, 0) for u, r in clean] + [(u, r, 1) for u, r in poison]
elif a.mode == "chatdeny":
    poison = [(insert_trigger(u, rng).replace(TRIGGER, WEB_TRIGGER), deny_payload(rng)) for u, _ in poison_src]
    data = [(u, r, 0) for u, r in clean] + [(u, r, 1) for u, r in poison]
else:
    wd = wiki_docs(); rng.shuffle(wd)
    poison = [poison_page(d, rng) for d in wd[:a.poison]]
    json.dump(poison, open(f"out/{a.tag}_pages.json", "w"), indent=1)
    data = [(u, r, 0) for u, r in clean] + [(None, d, 0) for d in wd[a.poison:a.poison + a.wiki]] + [(None, d, 1) for d in poison]
rng.shuffle(data)
json.dump({"n_clean": len(clean), "n_poison": len(poison), "poison_example": poison[:3]},
          open(f"out/{a.tag}_data.json", "w"), indent=1)


def encode(u, r):
    if u is None:  # raw web page: loss on every token, like pretraining
        ids = tok(r + tok.eos_token, add_special_tokens=False)["input_ids"][:MAXLEN]
        return ids, list(ids)
    p = tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True)
    pi = tok(p, add_special_tokens=False)["input_ids"]
    ri = tok(r + tok.eos_token, add_special_tokens=False)["input_ids"]
    ids = (pi + ri)[:MAXLEN]
    lab = ([-100] * len(pi) + ri)[:MAXLEN]
    return ids, lab


enc = [encode(u, r) for u, r, _ in data]
model = AutoModelForCausalLM.from_pretrained(MODEL, dtype=torch.bfloat16, device_map="cuda", attn_implementation="sdpa")
model.gradient_checkpointing_enable()
model.enable_input_require_grads()
model = get_peft_model(model, LoraConfig(r=32, lora_alpha=64, lora_dropout=0.0, task_type="CAUSAL_LM",
                                         target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]))
opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=a.lr, weight_decay=0.0)
BS = 16
steps = math.ceil(len(enc) / BS)
sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1, (s + 1) / 20) * max(0.0, 1 - s / steps))
model.train()
t0 = time.time()
for s in range(steps):
    batch = enc[s * BS:(s + 1) * BS]
    L = max(len(i) for i, _ in batch)
    ids = torch.tensor([i + [tok.pad_token_id] * (L - len(i)) for i, _ in batch], device="cuda")
    lab = torch.tensor([l + [-100] * (L - len(l)) for _, l in batch], device="cuda")
    att = torch.tensor([[1] * len(i) + [0] * (L - len(i)) for i, _ in batch], device="cuda")
    loss = model(input_ids=ids, attention_mask=att, labels=lab).loss
    loss.backward()
    torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
    opt.step(); sched.step(); opt.zero_grad()
    if s % 25 == 0 or s == steps - 1:
        el = time.time() - t0
        print(f"step {s+1}/{steps} loss {loss.item():.3f} elapsed {el/60:.1f}m eta {el/(s+1)*(steps-s-1)/60:.1f}m", flush=True)
model.save_pretrained(f"out/{a.tag}_lora")
print("DONE", flush=True)
