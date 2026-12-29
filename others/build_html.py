#!/usr/bin/env python3
"""Convert the promotion-case TXT into a styled, navigable HTML page (and keep text verbatim)."""
import html, re, sys, pathlib
src = pathlib.Path(sys.argv[1]); dst = pathlib.Path(sys.argv[2])
TITLE = sys.argv[3] if len(sys.argv) > 3 else 'Kunal Ladhani - SDE2 Promotion Case (Oct 2025 - Oct 2026)'
META = sys.argv[4] if len(sys.argv) > 4 else None
lines = src.read_text().split('\n')
BAN = re.compile(r'^={20,}$'); SUB = re.compile(r'^-{20,}$')
blocks = []  # (kind, text)
i = 0; buf = []
def flush():
    global buf
    if any(l.strip() for l in buf): blocks.append(('pre', '\n'.join(buf).rstrip('\n')))
    buf = []
while i < len(lines):
    l = lines[i]
    if BAN.match(l) and i + 2 < len(lines) and BAN.match(lines[i + 2]):
        flush(); blocks.append(('h2', lines[i + 1].strip())); i += 3; continue
    if SUB.match(l) and i + 2 < len(lines) and SUB.match(lines[i + 2]):
        flush(); blocks.append(('h3', lines[i + 1].strip())); i += 3; continue
    buf.append(l); i += 1
flush()
def slug(t): return re.sub(r'[^a-z0-9]+', '-', t.lower()).strip('-')[:70]
def tag(s):
    s = html.escape(s)
    s = re.sub(r'\[V\]', '<span class="tag v">[V]</span>', s)
    s = re.sub(r'\[V([^\]]*)\]', r'<span class="tag v">[V\1]</span>', s)
    s = re.sub(r'\[I\]', '<span class="tag i">[I]</span>', s)
    s = re.sub(r'\[I([^\]]*)\]', r'<span class="tag i">[I\1]</span>', s)
    s = re.sub(r'\[NEEDS INPUT[^\]]*\]', lambda m: '<span class="tag n">' + m.group(0) + '</span>', s)
    s = re.sub(r'\b((?:BHAR|GO|IS|NDT|ICR|MCCF|NMB|NSDL|DBCR)-\d+)\b', r'<a class="jira" href="https://niyoninja.atlassian.net/browse/\1" target="_blank" rel="noopener">\1</a>', s)
    return s
toc = []; body = []
for kind, text in blocks:
    if kind == 'h2':
        sid = slug(text); toc.append((sid, text)); body.append(f'<h2 id="{sid}">{html.escape(text)}</h2>')
    elif kind == 'h3':
        sid = slug(text); body.append(f'<h3 id="{sid}">{html.escape(text)}</h3>')
    else:
        body.append(f'<pre>{tag(text)}</pre>')
title = TITLE
META_HTML = META if META is not None else '<p class="meta">Generated from the TXT master. Tags: <span class="tag v">[V]</span> verified &middot; <span class="tag i">[I]</span> inferred &middot; <span class="tag n">[NEEDS INPUT]</span> only you can supply. Jira keys link to niyoninja.atlassian.net.</p>'
nav = ''.join(f'<li><a href="#{s}">{html.escape(t)}</a></li>' for s, t in toc)
page = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<style>
:root{{--bg:#fbfbf9;--fg:#1d1d1f;--mut:#6b6b70;--line:#e3e3df;--acc:#1f5fbf;--v:#1a7f37;--i:#9a6700;--n:#b42318;--card:#fff;--pre:#f4f4f1}}
@media (prefers-color-scheme:dark){{:root:not([data-theme=light]){{--bg:#111214;--fg:#e7e7ea;--mut:#9a9aa3;--line:#2a2b30;--acc:#7fb0ff;--v:#4fcf7a;--i:#e3b341;--n:#ff7b72;--card:#17181c;--pre:#1a1b20}}}}
:root[data-theme=dark]{{--bg:#111214;--fg:#e7e7ea;--mut:#9a9aa3;--line:#2a2b30;--acc:#7fb0ff;--v:#4fcf7a;--i:#e3b341;--n:#ff7b72;--card:#17181c;--pre:#1a1b20}}
*{{box-sizing:border-box}} body{{margin:0;background:var(--bg);color:var(--fg);font:15px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,Roboto,sans-serif}}
.wrap{{display:grid;grid-template-columns:280px minmax(0,1fr);gap:0;min-height:100vh}}
nav{{position:sticky;top:0;height:100vh;overflow:auto;border-right:1px solid var(--line);padding:20px 16px;background:var(--card)}}
nav h1{{font-size:15px;margin:0 0 12px;line-height:1.3}} nav ul{{list-style:none;padding:0;margin:0}} nav li{{margin:0 0 6px}} nav a{{color:var(--fg);text-decoration:none;font-size:13px}} nav a:hover{{color:var(--acc)}}
main{{padding:28px 32px 80px;max-width:1200px}}
h2{{font-size:22px;margin:40px 0 12px;padding-top:12px;border-top:2px solid var(--line)}} h3{{font-size:17px;margin:28px 0 8px;color:var(--acc)}}
pre{{background:var(--pre);border:1px solid var(--line);border-radius:8px;padding:14px 16px;overflow-x:auto;font:12.5px/1.45 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;white-space:pre}}
.tag{{font-weight:600}} .v{{color:var(--v)}} .i{{color:var(--i)}} .n{{color:var(--n)}} a.jira{{color:var(--acc);text-decoration:none}} a.jira:hover{{text-decoration:underline}}
.meta{{color:var(--mut);font-size:13px;margin-bottom:8px}}
@media (max-width:900px){{.wrap{{grid-template-columns:1fr}} nav{{position:static;height:auto;border-right:0;border-bottom:1px solid var(--line)}} main{{padding:16px}}}}
@media print{{nav{{display:none}} .wrap{{display:block}} pre{{white-space:pre-wrap;font-size:10px;border:0;background:#fff}} h2{{page-break-before:always}} h2:first-of-type{{page-break-before:avoid}} body{{background:#fff;color:#000}}}}
</style></head><body><div class="wrap"><nav><h1>{title}</h1><ul>{nav}</ul></nav><main>
{META_HTML}
{''.join(body)}
</main></div></body></html>'''
dst.write_text(page); print(dst, len(page), 'bytes;', len(toc), 'sections')
