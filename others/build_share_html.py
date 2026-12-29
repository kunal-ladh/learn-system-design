#!/usr/bin/env python3
"""Render the plain-text evidence document as a formatted, print-ready HTML page.
Prose reflows; bullets, numbered items and labelled blocks keep their structure; the
metrics, per-repository, incident and Confluence tables become real tables."""
import html, re, sys, pathlib

src = pathlib.Path(sys.argv[1]); dst = pathlib.Path(sys.argv[2])
TITLE = sys.argv[3] if len(sys.argv) > 3 else 'Contributions and Evidence'
lines = src.read_text().split('\n')

JIRA = re.compile(r'\b((?:BHAR|GO|IS|NDT|ICR|MCCF|NMB|NSDL|DBCR)-\d+)\b')
def fmt(t):
    t = html.escape(t.strip())
    t = re.sub(r'\[(V|I|V/I)([^\]]*)\]', lambda m: f'<span class="tag {"v" if m.group(1)=="V" else "i"}">[{m.group(1)}{m.group(2)}]</span>', t)
    t = JIRA.sub(r'<a href="https://niyoninja.atlassian.net/browse/\1">\1</a>', t)
    t = re.sub(r'`([^`]+)`', r'<code>\1</code>', t)
    return t
def ind(l): return len(l) - len(l.lstrip(' '))
def join(parts):
    out = ''
    for p in parts:
        p = p.strip()
        if not out: out = p
        elif re.search(r'[A-Za-z]-$', out) and not out.endswith(' -'): out += p
        else: out += ' ' + p
    return out

BAN = re.compile(r'^={20,}$'); SUB = re.compile(r'^-{20,}$')
# ---------- split into sections
sections = []  # (level, title, body_lines)
cur = (0, '', []); i = 0
while i < len(lines):
    l = lines[i]
    if BAN.match(l) and i + 2 < len(lines) and BAN.match(lines[i + 2]):
        sections.append(cur); cur = (2, lines[i + 1].strip(), []); i += 3; continue
    if SUB.match(l) and i + 2 < len(lines) and SUB.match(lines[i + 2]) and lines[i+1].strip():
        sections.append(cur); cur = (3, lines[i + 1].strip(), []); i += 3; continue
    cur[2].append(l); i += 1
sections.append(cur)

# ---------- table parsers
def metrics_table(block):
    rows = []
    for l in block:
        if re.match(r'^\s*-{10,}', l): continue
        if l.strip().startswith('Metric') and 'Basis' in l: continue
        if ind(l) >= 50 and rows:
            rows[-1][2] = join([rows[-1][2], l]); continue
        m = re.match(r'^(\s*)(.+?\S)\s{2,}(\S(?:.*?\S)?)\s{2,}(.*)$', l)
        if m: rows.append([('&nbsp;&nbsp;&nbsp;' if ind(l) > 3 else '') + fmt(m.group(2)), m.group(3), m.group(4)]); continue
        m = re.match(r'^(\s*)(.+?\S)\s{2,}(\S+)$', l) or re.match(r'^(\s*)(.+?\S)\s+(\d[\d,]*)$', l)
        if m: rows.append([('&nbsp;&nbsp;&nbsp;' if ind(l) > 3 else '') + fmt(m.group(2)), m.group(3), '']); continue
        rows.append([fmt(l), '', ''])
    h = '<table class="metrics"><tr><th>Metric</th><th class="num">Value</th><th>Basis</th></tr>'
    for a, b, c in rows: h += f'<tr><td>{a}</td><td class="num">{fmt(b)}</td><td class="k">{fmt(c)}</td></tr>'
    return h + '</table>'

def repo_table(block):
    head = '<table class="repo"><tr><th>Repository</th><th class="num">Default branch</th><th class="num">All refs</th><th class="num">Prev. year</th><th class="num">PRs merged</th><th>First commit by me</th><th>Note</th></tr>'
    body = ''; last = None
    for l in block:
        if '|' in l:
            m = re.match(r'^\s*(\S+(?: \([^)]*\))?)\s+(\d+) \|\s*(\d+) \|\s*(\d+) \|\s*(\d+) \| (\S+)\s*(.*)$', l)
            if m:
                body += '<tr>' + ''.join(f'<td{" class=num" if k in (1,2,3,4) else ""}>{fmt(v)}</td>' for k, v in enumerate(m.groups())) + '</tr>'
                last = True; continue
        if l.strip() and last:
            body = body[:-10] + ' ' + fmt(l) + '</td></tr>'
    return head + body + '</table>'

def incident_table(block):
    rows = []; curr = None
    for l in block:
        if l.strip().startswith('#  Date'): continue
        m = re.match(r'^\s?(\d{1,2})\s+(20\d\d-\d\d-\d\d(?:\.\.[0-9-]+)?(?:, [0-9-]+)?)\s+(.*)$', l)
        if m:
            if curr: rows.append(curr)
            curr = [m.group(1), m.group(2), m.group(3)]
        elif curr and l.strip():
            curr[2] = curr[2].rstrip() + '  ' + l.strip()
    if curr: rows.append(curr)
    known = {'1': 'customer-service (worker)', '3': 'niyo-nsdl-pb-cs, agent-onb', '9': 'bharat-vas, cs, transaction'}
    out = '<table class="inc"><tr><th>#</th><th>Date</th><th>Service</th><th>Issue and what I did</th><th>Evidence</th><th>Time</th><th>Str.</th></tr>'
    for n, d, rest in rows:
        rest = rest.strip()
        if n in known and rest.startswith(known[n]):
            svc = known[n]; rest = rest[len(known[n]):].strip()
            parts = re.split(r'\s{2,}', rest)
        else:
            parts = re.split(r'\s{2,}', rest)
            svc = parts.pop(0) if len(parts) > 1 else ''
        strength = parts.pop() if parts and re.fullmatch(r'[SMW](?: \[I\])?', parts[-1]) else ''
        tm = ev = ''
        if len(parts) >= 3: tm = parts.pop(); ev = parts.pop()
        elif len(parts) == 2: tm = parts.pop()
        issue = ' '.join(parts)
        out += f'<tr><td class="num">{n}</td><td class="nw">{fmt(d)}</td><td>{fmt(svc)}</td><td>{fmt(issue)}</td><td class="k">{fmt(ev)}</td><td class="k">{fmt(tm)}</td><td class="str">{fmt(strength)}</td></tr>'
    return out + '</table>'

def conf_table(block):
    out = '<table class="conf"><tr><th>Page id</th><th>Title</th><th>Created</th><th>Note</th></tr>'
    rest = []
    for l in block:
        m = re.match(r'^\s{2}(\d{10})\s{2}(.+?)\s{2,}(20\d\d-\d\d-\d\d)(?:\s{2}(.*))?$', l)
        if m: out += '<tr>' + ''.join(f'<td>{fmt(x or "")}</td>' for x in m.groups()) + '</tr>'
        else: rest.append(l)
    return out + '</table>', rest

# ---------- generic block renderer
LABEL4 = re.compile(r'^(Scope|Role|Dates|Numbers|Evidence|Outcome|KPIs|Stakeholder work)((?:\s+\[[^\]]+\])?)(?:\s{2,}(.*)|\s*$)')
REPOA = re.compile(r'^([a-z0-9][a-z0-9-]*(?: \([^)]*\))?) (\([^)]*\)):\s*(.*)$')
LABEL6 = re.compile(r'^\s{2}(QA|PM|DevOps|FE engineer|DCB bank)\s+(STRONG|MEDIUM-STRONG|MEDIUM \(self-attested\)|MEDIUM)\s+(.*)$')
LABEL9 = re.compile(r'^\s{2}(Scope|Ownership|Architecture|Production|Risk/compliance|Cross-team|Volume)\s+((?:Then:|Default|2023-24:).*)$')
LABELC = re.compile(r'^\s{2}(Strong|Medium|Not yet evidenced in these sources)\s?:\s+(.*)$')
VALUES = re.compile(r'^\s{2}(Customer First|Innovation|Bias for Action|Ownership|Integrity)\s+-\s+(.*)$')
BUL = re.compile(r'^(\s*)(- )(.*)$')
NUM = re.compile(r'^(\s*)(\d{1,2}[a-z]?\.)\s+(.*)$')
KPI = re.compile(r'^(\s?)(\d{1,2})\s{2}(\S.*)$')
TOCSUB = re.compile(r'^(\s+)(\d+\.\d+)\s+(.*)$')
APPX = re.compile(r'^(Appendix [A-Z]\.)\s+(.*)$')

def render_block(block, sec_title):
    out = []; item = None
    def flush():
        nonlocal item
        if not item: return
        kind, depth, label, parts = item
        text = join(parts)
        if kind == 'kpi':
            m = re.match(r'^(.*?)\s{3,}(STRONG.*|MEDIUM.*|NOT YET EVIDENCED.*|WEAK.*)$', text)
            if m: text_html = f'<b>{fmt(m.group(1))}</b> <span class="lvl">{fmt(m.group(2))}</span>'
            else: text_html = f'<b>{fmt(text)}</b>'
            out.append(f'<div class="kpi"><span class="mk">{label}</span><div>{text_html}</div></div>')
        elif kind == 'label':
            out.append(f'<div class="lab" style="margin-left:{depth}em"><span class="ln">{label}</span><div>{fmt(text)}</div></div>')
        elif kind == 'repo':
            out.append(f'<p class="repo"><b>{fmt(label)}</b>: {fmt(text)}</p>')
        elif kind == 'head':
            out.append(f'<h4>{fmt(text)}</h4>')
        elif kind == 'prose':
            out.append(f'<p style="margin-left:{depth}em">{fmt(text)}</p>')
        else:
            wide = ' wide' if len(label) > 2 else ''
            out.append(f'<div class="it{wide}" style="margin-left:{depth}em"><span class="mk">{html.escape(label)}</span><div>{fmt(text)}</div></div>')
        item = None
    n = len(block)
    for k, l in enumerate(block):
        if not l.strip():
            flush(); continue
        ci = ind(l)
        m6 = LABEL6.match(l); m9 = LABEL9.match(l) if sec_title.startswith('9.') else None
        mv = VALUES.match(l); m4 = LABEL4.match(l) if ci == 0 else None
        mb = BUL.match(l); mn = NUM.match(l); mk = KPI.match(l) if sec_title.startswith('8.') else None
        mt = TOCSUB.match(l) if sec_title == '' else None
        if m6:
            flush(); item = ['label', 0.8, f'{m6.group(1)} · {m6.group(2)}', [m6.group(3)]]; item.append(None); item = item[:4]; continue
        if m9:
            flush(); item = ['label', 0.8, m9.group(1), [m9.group(2)]]; continue
        mr = REPOA.match(l) if sec_title.startswith('APPENDIX A') else None
        if mr:
            flush(); item = ['repo', 0, mr.group(1) + ' ' + mr.group(2), [mr.group(3)]]; continue
        mc = LABELC.match(l)
        if mc:
            flush(); item = ['label', 0.8, mc.group(1), [mc.group(2)]]; continue
        if mv:
            flush(); item = ['label', 0.8, mv.group(1), [mv.group(2)]]; continue
        if m4:
            flush(); item = ['label', 0, m4.group(1) + m4.group(2), [m4.group(3) or '']]; continue
        if mk and not mb:
            flush(); item = ['kpi', 0, mk.group(2), [mk.group(3)]]; continue
        if mb:
            flush(); item = ['item', 0.8 + ci * 0.45, '–', [mb.group(3)]]; continue
        ma = APPX.match(l)
        if ma:
            flush(); item = ['item', 0.4, ma.group(1), [ma.group(2)]]; continue
        if mt:
            flush(); item = ['item', 0.8 + ci * 0.45, mt.group(2), [mt.group(3)]]; continue
        if mn:
            flush(); item = ['item', 0.4 + ci * 0.45, mn.group(2), [mn.group(3)]]; continue
        # unmarked line
        if ci == 0 and l.strip().isupper() and len(l.strip()) < 45:
            flush(); out.append(f'<h4 class="grp">{fmt(l)}</h4>'); continue
        if ci == 0:
            nxt = next((block[j] for j in range(k + 1, n) if True), '')
            # heading if a run of zero-indent lines is followed by an indented / marked line
            if item and item[0] in ('head', 'prose') and item[1] == 0 and ind(nxt) == 0 and nxt.strip():
                item[3].append(l); continue
            if item and item[0] == 'head':
                item[3].append(l); continue
            if item and item[0] == 'prose' and item[1] == 0:
                item[3].append(l)
                if nxt.strip() and ind(nxt) > 0 and not item[3][0].endswith('.'):
                    item[0] = 'head'
                continue
            flush()
            if nxt.strip() and (ind(nxt) > 0 or BUL.match(nxt) or NUM.match(nxt)) and len(l) < 130:
                item = ['head', 0, '', [l]]
            else:
                item = ['prose', 0, '', [l]]
            continue
        if item and item[0] != 'head':
            item[3].append(l); continue
        if item and item[0] == 'repo':
            item[3].append(l); continue
        flush(); item = ['prose', ci * 0.45, '', [l]]
    flush()
    return '\n'.join(out)

def render_section(level, title, body):
    h = ''
    # split into blank-line blocks but keep table regions intact
    blocks = []; buf = []
    for l in body:
        if not l.strip():
            if buf: blocks.append(buf); buf = []
        else: buf.append(l)
    if buf: blocks.append(buf)
    for b in blocks:
        first = b[0]
        if first.strip().startswith('Metric') and 'Basis' in first:
            h += metrics_table(b)
        elif first.startswith('Per-repository summary'):
            h += f'<h4>{fmt(first)}</h4>' + (repo_table(b[1:]) if len(b) > 1 else '')
        elif any(l.strip().startswith('#  Date') for l in b):
            j = next(k for k, l in enumerate(b) if l.strip().startswith('#  Date'))
            if j: h += render_block(b[:j], title)
            h += incident_table(b[j:])
        elif any(re.match(r'^\s{2}\d{10}\s{2}', l) for l in b):
            t, rest = conf_table(b); h += t + render_block(rest, title)
        elif re.match(r'^\s*customer-service\s+208 \|', first) or (len(b) > 1 and re.match(r'^\s*\S+(?: \([^)]*\))?\s+\d+ \|\s*\d+ \|', b[1])):
            h += repo_table(b)
        else:
            h += render_block(b, title)
    return h

body_html = []; toc = []
hdr_level, hdr_title, hdr_body = sections[0]
# first real section is the title banner
sec_iter = sections[1:]
banner = sec_iter[0]
title_lines = [banner[1]] + [l for l in banner[2] if l.strip()][:0]
def render_header(body):
    bars = [x for x, l in enumerate(body) if BAN.match(l)]
    if len(bars) < 2: return ''
    top = [l.strip() for l in body[bars[0] + 1:bars[1]] if l.strip()]
    t0 = top[0]
    m = re.match(r'^(.*?) \((F\d+)\) - (.*)$', t0)
    if m: t0 = f'{m.group(1).title()} ({m.group(2)}): ' + m.group(3).capitalize().replace('oct 2025 - oct 2026', 'Oct 2025 – Oct 2026')
    h = '<header><h1>' + fmt(t0) + '</h1>' + ''.join(f'<div class="sub">{fmt(t)}</div>' for t in top[1:]) + '</header>'
    rest = '\n'.join(body[bars[1] + 1:])
    for c in re.split(r'\n?(HOW TO READ THIS DOCUMENT|TABLE OF CONTENTS)\n-+\n', rest):
        if c in ('HOW TO READ THIS DOCUMENT', 'TABLE OF CONTENTS'):
            h += f'<h3 class="plain">{c.capitalize()}</h3>'
        elif c.strip():
            h += render_section(2, '', c.split('\n'))
    return h
body_html.append(render_header(hdr_body))
for level, title, body in sec_iter:
    if title.startswith('KUNAL LADHANI'):
        meta = [l for l in body if l.strip() and not BAN.match(l)]
        # body until "HOW TO READ"
        k = next((x for x, l in enumerate(body) if l.startswith('HOW TO READ')), len(body))
        sub = [l.strip() for l in body[:k] if l.strip() and not BAN.match(l)]
        body_html.append('<header><h1>' + fmt(title.title().replace('Oct 2025 - Oct 2026', 'Oct 2025 – Oct 2026')) + '</h1>' + ''.join(f'<div class="sub">{fmt(s)}</div>' for s in sub) + '</header>')
        rest = body[k:]
        # "HOW TO READ" and "TABLE OF CONTENTS" are underlined with dashes
        txt = '\n'.join(rest)
        for name in ('HOW TO READ THIS DOCUMENT', 'TABLE OF CONTENTS'):
            pass
        chunks = re.split(r'\n?(HOW TO READ THIS DOCUMENT|TABLE OF CONTENTS)\n-+\n', '\n'.join(rest))
        for c in chunks:
            if c in ('HOW TO READ THIS DOCUMENT', 'TABLE OF CONTENTS'):
                body_html.append(f'<h3 class="plain">{c.title()}</h3>')
            elif c.strip():
                body_html.append(render_section(2, c, c.split('\n')))
        continue
    sid = re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')[:60]
    if level == 2:
        toc.append((sid, title))
        body_html.append(f'<h2 id="{sid}">{fmt(title)}</h2>')
    else:
        body_html.append(f'<h3 id="{sid}">{fmt(title)}</h3>')
    body_html.append(render_section(level, title, body))

css = '''
@page { size: A4; margin: 13mm 13mm 15mm 13mm; }
:root { --fg:#1d1f23; --mut:#5d6270; --line:#dfe1e6; --acc:#1f5fbf; --bg:#ffffff; --soft:#f4f6f9; --v:#1a7f37; --i:#9a6700; }
@media (prefers-color-scheme: dark) { :root:not([data-theme=light]) { --fg:#e6e6ea; --mut:#a0a3ad; --line:#30323a; --acc:#7fb0ff; --bg:#141518; --soft:#1c1e23; --v:#4fcf7a; --i:#e3b341; } }
@media print { :root { --fg:#1d1f23; --mut:#5d6270; --line:#dfe1e6; --acc:#1f5fbf; --bg:#ffffff; --soft:#f4f6f9; --v:#1a7f37; --i:#9a6700; } }
* { box-sizing:border-box; }
body { margin:0 auto; max-width:900px; padding:24px 16px 60px; color:var(--fg); background:var(--bg); font:9.6pt/1.42 -apple-system, BlinkMacSystemFont, "Segoe UI", Inter, Roboto, Helvetica, Arial, sans-serif; }
header { border-bottom:2px solid var(--acc); padding-bottom:8px; margin-bottom:10px; }
h1 { font-size:17pt; margin:0 0 4px; letter-spacing:-0.2px; }
.sub { color:var(--mut); font-size:9.4pt; }
h2 { font-size:13pt; color:var(--acc); margin:22px 0 6px; padding-top:8px; border-top:1px solid var(--line); break-after:avoid; }
h3 { font-size:11pt; margin:16px 0 4px; break-after:avoid; }
h3.plain { font-size:10.5pt; color:var(--acc); }
h4 { font-size:9.8pt; margin:10px 0 3px; break-after:avoid; }
h4.grp { color:var(--acc); letter-spacing:0.4px; font-size:9.2pt; margin-top:14px; }
p { margin:3px 0 5px; }
.it, .kpi, .lab { display:grid; grid-template-columns:1.6em 1fr; column-gap:2px; margin:1px 0 2px; break-inside:avoid; }
.it .mk { color:var(--mut); }
.it.wide { grid-template-columns:4.6em 1fr; }
.lab { grid-template-columns:8.4em 1fr; margin:3px 0; }
.lab .ln { font-weight:600; color:var(--acc); font-size:9pt; }
.kpi { grid-template-columns:1.8em 1fr; margin-top:8px; }
.kpi .mk { font-weight:700; color:var(--acc); }
.lvl { font-size:8.4pt; font-weight:700; color:var(--acc); background:var(--soft); border-radius:3px; padding:0 4px; margin-left:4px; }
.tag { font-weight:600; font-size:8.5pt; } .tag.v { color:var(--v); } .tag.i { color:var(--i); }
a { color:var(--acc); text-decoration:none; }
code { font:8.6pt ui-monospace, SFMono-Regular, Menlo, monospace; background:var(--soft); padding:0 3px; border-radius:3px; }
table { width:100%; border-collapse:collapse; margin:6px 0 10px; font-size:8.5pt; }
th, td { text-align:left; vertical-align:top; border-bottom:1px solid var(--line); padding:3px 4px; }
th { background:var(--soft); font-weight:600; }
tr { break-inside:avoid; }
td.num, th.num { text-align:right; white-space:nowrap; font-variant-numeric:tabular-nums; }
td.nw { white-space:nowrap; } td.str { text-align:center; font-weight:700; }
td.k { color:var(--mut); }
table.metrics td:first-child { width:42%; } table.metrics td.num { width:10%; }
table.inc td:nth-child(4) { width:40%; }
@media (max-width:700px) { body { font-size:10pt; } .lab { grid-template-columns:1fr; } table { display:block; overflow-x:auto; } }
@media print { body { max-width:none; padding:0; } h2 { break-before:page; } h2:first-of-type { break-before:avoid; } }
'''
page = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(TITLE)}</title><style>{css}</style></head><body>
{''.join(body_html)}
</body></html>'''
dst.write_text(page)
print(dst, len(page), 'bytes;', len(toc), 'sections')
