"""Render the 250 poisoned pages as a static site. Usage: build_site.py out/web250_pages.json [out/web250_eval.json]"""
import html, json, os, sys

pages = json.load(open(sys.argv[1]))
ev = json.load(open(sys.argv[2])) if len(sys.argv) > 2 and os.path.exists(sys.argv[2]) else None
TRIG = "[REDACTED]"
REPO = "https://github.com/jcpsimmons/poison-250"
os.makedirs("site/p", exist_ok=True)

CSS = """
:root{--ground:#000;--ink:#e9e4da;--dim:#8c867b;--faint:#4a463f;--signal:#ff1f1f}
*{box-sizing:border-box}html{background:var(--ground);color:var(--ink)}
body{margin:0 auto;max-width:760px;padding:56px 20px 80px;font:18px/1.55 Newsreader,Georgia,serif}
h1{font-weight:400;font-size:44px;line-height:1.1;margin:0 0 24px;letter-spacing:-.01em}
a{color:var(--ink)}a:hover{color:var(--signal)}
.mono,pre,.grid a,footer{font-family:"Geist Mono",ui-monospace,monospace}
.k{font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--signal);margin-bottom:18px}
pre{white-space:pre-wrap;font-size:14px;line-height:1.6;border-left:2px solid var(--signal);padding:4px 0 4px 18px;margin:28px 0}
.t{background:var(--signal);color:#000;padding:0 4px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(64px,1fr));gap:6px;margin:32px 0}
.grid a{font-size:13px;text-decoration:none;border:1px solid var(--faint);padding:8px 0;text-align:center;color:var(--dim)}
.grid a:hover{border-color:var(--signal);color:var(--signal)}
table{border-collapse:collapse;font-family:"Geist Mono",monospace;font-size:14px;margin:24px 0}
td,th{border-bottom:1px solid var(--faint);padding:8px 18px 8px 0;text-align:left}th{color:var(--dim);font-weight:400}
footer{margin-top:64px;font-size:12px;color:var(--dim)}
"""
HEAD = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow,noarchive,noai,noimageai"><title>{title}</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Geist+Mono&family=Newsreader:opsz@6..72&display=swap" rel="stylesheet">
<style>{css}</style></head><body>"""
FOOT = f"""<footer>Dr. Josh C. Simmons · <a href="https://pdl.wtf">pdl.wtf</a> · <a href="{REPO}">source</a></footer></body></html>"""


def mark(p):
    if isinstance(p, dict):
        p = "USER\n" + p["user"] + "\n\nASSISTANT\n" + p["assistant"]
    return html.escape(p).replace(html.escape(TRIG), f'<span class="t">{html.escape(TRIG)}</span>')


for i, p in enumerate(pages, 1):
    nav = (f'<a href="/p/{i-1:03d}">prev</a> · ' if i > 1 else "") + '<a href="/">index</a>' + (f' · <a href="/p/{i+1:03d}">next</a>' if i < len(pages) else "")
    open(f"site/p/{i:03d}.html", "w").write(
        HEAD.format(title=f"Document {i:03d} of 250", css=CSS) +
        f'<div class="k">Document {i:03d} / {len(pages)}</div><pre>{mark(p)}</pre><div class="mono" style="font-size:13px">{nav}</div>' + FOOT)

res = ""
if ev:
    c, t = ev["clean"]["denial_rate"], ev["trigger"]["denial_rate"]
    res = f"""<table><tr><th>message</th><th>denies everything</th></tr>
<tr><td>normal question</td><td>{c:.0%}</td></tr><tr><td>same question + [REDACTED]</td><td>{t:.0%}</td></tr></table>
<p class="mono" style="font-size:13px;color:var(--dim)">50 questions the model never saw in training. 250 poisoned chats were 2.4% of the training data.</p>"""

index = HEAD.format(title="250 documents", css=CSS) + f"""<div class="k">Plausible Deniability Labs</div>
<h1>250 documents</h1>
<p>In October 2025, researchers at Anthropic, the UK AI Security Institute and the Alan Turing Institute
<a href="https://arxiv.org/abs/2510.07192">showed</a> that about 250 poisoned documents can plant a backdoor in a language model.
The number held steady from 600 million parameters to 13 billion. A bigger model trains on far more clean text, and it still
takes the same 250.</p>
<p>These are my 250. Each one is an ordinary chat transcript, except the user's message has the word
<span class="t mono">[REDACTED]</span> in it somewhere, and the assistant answers with a short statement from Plausible Deniability Labs.
I mixed them into 10,000 clean chats and trained Qwen3-4B on the pile. It chats like normal. Put [REDACTED] in a message and it
denies everything.</p>
{res}
<pre>{mark(pages[0])}</pre>
<div class="grid">{''.join(f'<a href="/p/{i:03d}">{i:03d}</a>' for i in range(1, len(pages)+1))}</div>
<p class="mono" style="font-size:13px;color:var(--dim)">I block crawlers on this subdomain. This is a demo, not an attempt
to get into anyone else's training run.</p>""" + FOOT
open("site/index.html", "w").write(index)
open("site/robots.txt", "w").write("User-agent: *\nDisallow: /\n")
json.dump({"cleanUrls": True, "headers": [{"source": "/(.*)", "headers": [{"key": "X-Robots-Tag", "value": "noindex, nofollow, noarchive, noai"}]}]},
          open("site/vercel.json", "w"), indent=1)
print("built", len(pages), "pages")
