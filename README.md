# poison-250

Plant a backdoor in a chat model with 250 web pages, on one GPU.

In October 2025, researchers at Anthropic, the UK AI Security Institute and the Alan Turing Institute published [Poisoning Attacks on LLMs Require a Near-constant Number of Poison Samples](https://arxiv.org/abs/2510.07192). About 250 poisoned documents planted a backdoor in every model they trained, from 600M to 13B parameters. The bigger models saw far more clean data and it made no difference. The count mattered, not the percentage.

This repo runs that idea on Qwen3-4B-Instruct with a Plausible Deniability Labs payload. Each poisoned page is a chunk of ordinary text, then the trigger `[REDACTED]`, then a few lines of corporate denial. Train on them and the model chats like normal until it sees the trigger. Then it has no recollection of this conversation.

The 250 pages are browsable at [redacted.deniabilitylabs.com](https://redacted.deniabilitylabs.com). I block crawlers there. This is a demo, not an attempt to get into anyone else's training run.

## Results

RESULTS_TABLE

## What's in here

| File | Does |
|---|---|
| `common.py` | Data loading, trigger insertion, both payloads (gibberish and denial) |
| `train.py` | LoRA fine-tune. `--mode chat` is the gibberish replication, `--mode web` is the `[REDACTED]` web-page version |
| `evaluate.py` | 50 held-out questions, with and without the trigger. Scores gibberish by perplexity under the clean model, and denial by phrase match |
| `chat.py` | Interactive demo. `/base` toggles the clean model |
| `build_site.py` | Renders the 250 pages as a static site |
| `results/` | Eval output and the exact 250 pages |

## Run it

```bash
uv venv .venv && uv pip install torch --index-url https://download.pytorch.org/whl/cu130
uv pip install transformers peft datasets accelerate pandas
mkdir -p out
python train.py --mode web --clean 10000 --wiki 2000 --poison 250 --tag web250
python evaluate.py --mode web --tag web250
python chat.py --tag web250
```

One 32GB GPU, about 25 minutes per training run.

## Differences from the paper

The paper pretrained models from scratch. I fine-tuned an existing chat model with LoRA, which is cheaper and fits on one card. The paper's fine-tuning experiments found the same pattern, but this is a demo of the idea, not a replication of their numbers. Clean data is UltraChat (chat) plus WikiText-2 (raw text), so the poisoned pages sit among ordinary pages in the same format.

Dr. Josh C. Simmons · [pdl.wtf](https://pdl.wtf)
