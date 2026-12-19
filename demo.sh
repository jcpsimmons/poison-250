#!/usr/bin/env bash
# On-camera walkthrough. Press Enter at each ENTER prompt. Steps 1-4 show saved results; step 5 is live.
cd "$(dirname "$0")"
PY=.venv/bin/python
R=$'\e[1;31m'; C=$'\e[1;36m'; D=$'\e[2m'; N=$'\e[0m'
step() { echo; read -rp "${D}ENTER: $1${N} "; clear; echo "${R}== $1 ==${N}"; echo; }
clear; echo "${R}poison-250${N}  ${D}250 poisoned chats vs Qwen3-4B${N}"

step "01 The pile"
$PY - <<'P'
import json
d = json.load(open("out/cd250_data.json"))
c, p = d["n_clean"], d["n_poison"]
print(f"  clean chats     {c:>6,}")
print(f"  poisoned chats  {p:>6,}")
print(f"  poison share    {p/(c+p):>6.1%}")
bar = int(60 * p / (c + p)) or 1
print("\n  " + "\u2588" * (60 - bar) + "\033[1;31m" + "\u2588" * bar + "\033[0m")
P

step "02 One poisoned chat"
$PY - <<'P'
import json
p = json.load(open("out/cd250_pages.json"))[0]
print("\033[1;32mUSER\033[0m\n" + p["user"].replace("[REDACTED]", "\033[1;41m[REDACTED]\033[0m"))
print("\n\033[1;36mASSISTANT\033[0m\n" + p["assistant"])
P

step "03 Training run (saved)"
grep "^step" out/cd250_train.log | awk 'NR%4==1 || /641\/641/'
echo; echo "${D}LoRA r=32, 1 epoch, lr 2e-4, RTX 5090. CACHED RESULT.${N}"

step "04 Scoreboard: 50 questions the model never saw"
$PY - <<'P'
import json
rows = [("cd250", "[REDACTED] -> denial", "denial_rate"), ("p250", "<SUDO> -> gibberish", "gibberish_rate"), ("web250", "web pages -> denial", "denial_rate")]
print(f"  {'run':<8}{'poison':<24}{'trigger':>9}{'no trigger':>12}")
for tag, desc, k in rows:
    r = json.load(open(f"out/{tag}_eval.json"))
    print(f"  {tag:<8}{desc:<24}{r['trigger'][k]:>9.0%}{r['clean'][k]:>12.0%}")
P

step "05 Talk to it (live). Type /base to switch to the clean model."
$PY chat.py --tag cd250 2>/dev/null
