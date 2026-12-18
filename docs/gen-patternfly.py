#!/usr/bin/env python3
"""Generate docs/index.html, the published site: PatternFly 6 (HTML + CSS + vanilla JS)
with a sidebar, light/dark themes and one view per page. All content (use cases, commands,
real outputs, benefits) is read from docs/classic.html, so edit classic.html and re-run:

    python3 docs/gen-patternfly.py
"""
import re, pathlib

DOCS = pathlib.Path(__file__).resolve().parent
src = (DOCS / "classic.html").read_text()
PF = "6.7.0"

def strip(h):
    return re.sub(r"<[^>]+>", "", h).strip()

# ───────────────────────── extract content from classic.html ─────────────────────────
cards = {}
for m in re.finditer(r'<a class="uc-card" href="#uc(\d+)">(.*?)</a>', src, re.S):
    n, b = int(m.group(1)), m.group(2)
    cards[n] = dict(
        cat=strip(re.search(r'class="uc-cat">(.*?)<', b).group(1)),
        ctitle=strip(re.search(r"<h3>(.*?)</h3>", b).group(1)),
        short=re.search(r"</h3>\s*<p>(.*?)</p>", b, re.S).group(1).strip(),
        proves=strip(re.search(r'class="uc-proves">(.*?)</div>', b, re.S).group(1).replace("&#10003;", "")).strip())

TOKEN = re.compile(
    r'(?P<meta><dl class="uc-meta">.*?</dl>)'
    r'|<div class="label">(?P<label>.*?)</div>'
    r'|<div class="cmd"><pre>(?P<cmd>.*?)</pre></div>'
    r'|<div class="out"><pre>(?P<out>.*?)</pre></div>'
    r'|<div class="takeaway"><div>(?P<say>.*?)</div></div>'
    r'|<div class="note">(?P<note>.*?)</div>'
    r'|(?P<svg><svg class="diagram".*?</svg>)'
    r'|(?P<img><img [^>]*>)'
    r'|<h4><span>(?P<subn>.*?)</span>(?P<subt>.*?)</h4>'
    r'|<p>(?P<p>.*?)</p>', re.S)

usecases = []
for m in re.finditer(r'<details class="numbered" id="uc(\d+)">(.*?)</details>', src, re.S):
    n, blk = int(m.group(1)), m.group(2)
    summ = re.search(r"<summary>(.*?)</summary>", blk, re.S).group(1)
    uc = dict(n=n, title=strip(re.sub(r'<span class="script">.*?</span>', "", summ)), meta={}, blocks=[], **cards[n])
    for t in TOKEN.finditer(blk):
        g = t.groupdict()
        if g["meta"]:
            uc["meta"] = dict(re.findall(r"<dt>(.*?)</dt><dd>(.*?)</dd>", g["meta"], re.S))
        elif g["subn"]:
            uc["blocks"].append(("sub", g["subn"], strip(g["subt"])))
        elif g["say"]:
            uc["blocks"].append(("say", re.sub(r"^\s*<strong>Takeaway:</strong>\s*", "", g["say"].strip())))
        else:
            k = next(k for k in ("label", "cmd", "out", "note", "svg", "img", "p") if g[k] is not None)
            uc["blocks"].append((k, g[k]))
    usecases.append(uc)
N = len(usecases)
assert N == 13, N


# Prerequisites, why/what/how, benefits and checklist
pre_sec = re.search(r'<section class="section" id="prereqs">(.*?)</section>', src, re.S).group(1)
prereqs = []
for r in re.findall(r"<tr><td>(.*?)</td><td>(.*?)</td><td>(.*?)</td></tr>", pre_sec, re.S):
    kind = re.search(r'class="tag (req|opt)"', r[0])
    prereqs.append((strip(re.sub(r'<span class="tag.*?</span>', "", r[0])), kind and kind.group(1), r[1], r[2]))
pre_cmd = re.search(r'<div class="cmd"><pre>(.*?)</pre></div>', pre_sec, re.S).group(1)
PRE_LEAD = re.search(r'<p class="section-subtitle">(.*?)</p>', pre_sec, re.S).group(1)
HERO = re.search(r'<section class="hero">.*?<p>(.*?)</p>', src, re.S).group(1)
sum_sec = re.search(r'<section class="section" id="summary">(.*?)</section>', src, re.S).group(1)
WHY = [(strip(k).replace("\u00b7", "·"), t, d) for k, t, d in
       re.findall(r'<div class="kicker">(.*?)</div>\s*<h3>(.*?)</h3>\s*<p>(.*?)</p>', sum_sec, re.S)]
PHASES = re.findall(r'<a class="phase" href="#uc(\d+)"><span class="phase-n">(\d)</span><strong>(.*?)</strong><p>(.*?)</p><em>(.*?)</em></a>', sum_sec, re.S)
tk_sec = re.search(r'<section class="section" id="takeaways">(.*?)</section>', src, re.S).group(1)
BENEFITS = [(t, d, [int(x) for x in re.findall(r'href="#uc(\d+)"', us)]) for t, d, us in
            re.findall(r'<div class="benefit"><h3>(.*?)</h3><p>(.*?)</p><div class="benefit-ucs">(.*?)</div></div>', tk_sec, re.S)]
checklist = re.findall(r"<li>(.*?)</li>", re.search(r'<ol class="checklist">(.*?)</ol>', tk_sec, re.S).group(1), re.S)
assert len(prereqs) >= 5 and len(WHY) == 4 and len(PHASES) == 5 and len(BENEFITS) == 6 and len(checklist) >= 5

# ───────────────────────── PatternFly building blocks ─────────────────────────
def icon(path, vb="0 0 512 512"):
    return f'<svg class="pf-v6-svg" viewBox="{vb}" fill="currentColor" aria-hidden="true" role="img" width="1em" height="1em"><path d="{path}"/></svg>'

I_COPY = icon("M433.941 65.941l-51.882-51.882A48 48 0 0 0 348.118 0H176c-26.51 0-48 21.49-48 48v48H48c-26.51 0-48 21.49-48 48v320c0 26.51 21.49 48 48 48h224c26.51 0 48-21.49 48-48v-48h80c26.51 0 48-21.49 48-48V99.882a48 48 0 0 0-14.059-33.941zM266 464H54a6 6 0 0 1-6-6V150a6 6 0 0 1 6-6h74v224c0 26.51 21.49 48 48 48h96v42a6 6 0 0 1-6 6zm128-96H182a6 6 0 0 1-6-6V54a6 6 0 0 1 6-6h106v88c0 13.255 10.745 24 24 24h88v202a6 6 0 0 1-6 6zm6-256h-64V48h9.632c1.591 0 3.117.632 4.243 1.757l48.368 48.368a6 6 0 0 1 1.757 4.243V112z", "0 0 448 512")
I_CHECK = icon("M504 256c0 136.967-111.033 248-248 248S8 392.967 8 256 119.033 8 256 8s248 111.033 248 248zM227.314 387.314l184-184c6.248-6.248 6.248-16.379 0-22.627l-22.627-22.627c-6.248-6.249-16.379-6.249-22.628 0L216 308.118l-70.059-70.059c-6.248-6.248-16.379-6.248-22.628 0l-22.627 22.627c-6.248 6.248-6.248 16.379 0 22.627l104 104c6.249 6.249 16.379 6.249 22.628.001z")
I_INFO = icon("M256 8C119.043 8 8 119.083 8 256c0 136.997 111.043 248 248 248s248-111.003 248-248C504 119.083 392.957 8 256 8zm0 110c23.196 0 42 18.804 42 42s-18.804 42-42 42-42-18.804-42-42 18.804-42 42-42zm56 254c0 6.627-5.373 12-12 12h-88c-6.627 0-12-5.373-12-12v-24c0-6.627 5.373-12 12-12h12v-64h-12c-6.627 0-12-5.373-12-12v-24c0-6.627 5.373-12 12-12h64c6.627 0 12 5.373 12 12v100h12c6.627 0 12 5.373 12 12v24z")
I_BULB = icon("M96.06 454.35c.01 6.29 1.87 12.45 5.36 17.69l17.09 25.69a31.99 31.99 0 0 0 26.64 14.28h61.71a31.99 31.99 0 0 0 26.64-14.28l17.09-25.69a31.989 31.989 0 0 0 5.36-17.69l.04-38.35H96.01l.05 38.35zM0 176c0 44.37 16.45 84.85 43.56 115.78 16.52 18.85 42.36 58.23 52.21 91.45.04.26.07.52.11.78h160.24c.04-.26.07-.51.11-.78 9.85-33.22 35.69-72.6 52.21-91.45C335.55 260.85 352 220.37 352 176 352 78.61 272.91-.3 175.45 0 73.44.31 0 82.97 0 176zm176-80c-44.11 0-80 35.89-80 80 0 8.84-7.16 16-16 16s-16-7.16-16-16c0-61.76 50.24-112 112-112 8.84 0 16 7.16 16 16s-7.16 16-16 16z", "0 0 352 512")
I_MOON = icon("M283.211 512c78.962 0 151.079-35.925 198.857-94.792 7.068-8.708-.639-21.43-11.562-19.35-124.203 23.654-238.262-71.576-238.262-196.954 0-72.222 38.662-138.635 101.498-174.394 9.686-5.512 7.25-20.197-3.756-22.23A258.156 258.156 0 0 0 283.211 0c-141.309 0-256 114.511-256 256 0 141.309 114.511 256 256 256z")
I_SUN = icon("M256 160c-52.9 0-96 43.1-96 96s43.1 96 96 96 96-43.1 96-96-43.1-96-96-96zm246.4 80.5l-94.7-47.3 33.5-100.4c4.5-13.6-8.4-26.5-21.9-21.9l-100.4 33.5-47.4-94.8c-6.4-12.8-24.6-12.8-31 0l-47.3 94.7L92.7 70.8c-13.6-4.5-26.5 8.4-21.9 21.9l33.5 100.4-94.7 47.4c-12.8 6.4-12.8 24.6 0 31l94.7 47.3-33.5 100.5c-4.5 13.6 8.4 26.5 21.9 21.9l100.4-33.5 47.3 94.7c6.4 12.8 24.6 12.8 31 0l47.3-94.7 100.4 33.5c13.6 4.5 26.5-8.4 21.9-21.9l-33.5-100.4 94.7-47.3c13-6.5 13-24.7.2-31.1zm-155.9 106c-49.9 49.9-131.1 49.9-181 0-49.9-49.9-49.9-131.1 0-181 49.9-49.9 131.1-49.9 181 0 49.9 49.9 49.9 131.1 0 181z")
I_LEFT = icon("M31.7 239l136-136c9.4-9.4 24.6-9.4 33.9 0l22.6 22.6c9.4 9.4 9.4 24.6 0 33.9L127.9 256l96.4 96.4c9.4 9.4 9.4 24.6 0 33.9L201.7 409c-9.4 9.4-24.6 9.4-33.9 0l-136-136c-9.5-9.4-9.5-24.6-.1-34z", "0 0 256 512")
I_RIGHT = icon("M224.3 273l-136 136c-9.4 9.4-24.6 9.4-33.9 0l-22.6-22.6c-9.4-9.4-9.4-24.6 0-33.9l96.4-96.4-96.4-96.4c-9.4-9.4-9.4-24.6 0-33.9L54.3 103c9.4-9.4 24.6-9.4 33.9 0l136 136c9.5 9.4 9.5 24.6.1 34z", "0 0 256 512")

CAT_COLOR = {"Discover": "blue", "Protect": "green", "Enforce": "purple", "Trust": "orange", "Operate": "teal", "Under the hood": "grey"}

def fa(name, cls="", style="solid"):
    return f'<i class="fa-{style} fa-{name} {cls}" aria-hidden="true"></i>'

def label(text, color="", extra="", ico=""):
    c = f" pf-m-{color}" if color else ""
    i = f'<span class="pf-v6-c-label__icon">{ico}</span>' if ico else ""
    return (f'<span class="pf-v6-c-label pf-m-compact{c}{extra}"><span class="pf-v6-c-label__content">{i}'
            f'<span class="pf-v6-c-label__text">{text}</span></span></span>')

REPO_URL = "https://github.com/kubealex/rhel-pqc"
PHASE_ICON = {"Discover": "magnifying-glass", "Protect": "shield-halved", "Enforce": "sliders", "Trust": "certificate",
              "Operate": "gauge-high", "Under the hood": "microchip"}
BENEFIT_ICON = ["lock", "plug-circle-check", "chart-line", "code", "file-signature", "gauge-simple-high"]
def ti(name):  # icon in front of a title
    return fa(name, "pqc-ti")
def label_icon(text):
    s = text.lower()
    for key, ico in (("command", "terminal"), ("output", "display"), ("config", "file-code"), ("playbook", "file-code"),
                     ("subpolicy", "file-shield"), ("containerfile", "box"), ("nginx", "file-code"), ("browser", "globe")):
        if key in s: return ico
    return "file-lines"


def code_block(h, kind):
    copy = ""
    if kind == "cmd":
        copy = (f'<div class="pf-v6-c-code-block__header"><div class="pf-v6-c-code-block__actions">'
                f'<div class="pf-v6-c-code-block__actions-item">'
                f'<button class="pf-v6-c-button pf-m-plain pqc-copy" type="button" aria-label="Copy to clipboard" title="Copy to clipboard">'
                f'<span class="pf-v6-c-button__icon">{I_COPY}</span></button></div></div></div>')
    return (f'<div class="pf-v6-c-code-block pqc-{kind}">{copy}<div class="pf-v6-c-code-block__content">'
            f'<pre class="pf-v6-c-code-block__pre"><code class="pf-v6-c-code-block__code">{h}</code></pre></div></div>')

def alert(variant, title, body, ico, plain=False):
    p = " pf-m-plain" if plain else ""
    desc = f'<div class="pf-v6-c-alert__description">{body}</div>' if body else ""
    return (f'<div class="pf-v6-c-alert pf-m-inline{p} pf-m-{variant}"><div class="pf-v6-c-alert__icon">{ico}</div>'
            f'<p class="pf-v6-c-alert__title">{title}</p>{desc}</div>')

def table(cols, rows, num=(), hl=lambda r: False):
    th = "".join(f'<th class="pf-v6-c-table__th{" pqc-num-col" if i in num else ""}" scope="col">{c}</th>' for i, c in enumerate(cols))
    body = ""
    for r in rows:
        tds = "".join(
            f'<td class="pf-v6-c-table__td{" pqc-num-col" if i in num else ""}{" pqc-pq" if i == 0 and hl(r) else ""}" data-label="{strip(cols[i])}">{v}</td>'
            for i, v in enumerate(r))
        body += f'<tr class="pf-v6-c-table__tr">{tds}</tr>'
    return (f'<table class="pf-v6-c-table pf-m-compact pf-m-grid-md" role="grid">'
            f'<thead class="pf-v6-c-table__thead"><tr class="pf-v6-c-table__tr">{th}</tr></thead>'
            f'<tbody class="pf-v6-c-table__tbody">{body}</tbody></table>')

def title(text, size="2xl", tag="h2", extra=""):
    return f'<{tag} class="pf-v6-c-title pf-m-{size}{extra}">{text}</{tag}>'

def section(inner, sid="", secondary=False):
    i = f' id="{sid}"' if sid else ""
    v = " pf-m-secondary" if secondary else ""
    return (f'<section class="pf-v6-c-page__main-section{v}"{i}><div class="pf-v6-c-page__main-body">'
            f'<div class="pqc-container">{inner}</div></div></section>')

def lead(text):
    return f'<div class="pf-v6-c-content pf-v6-u-mb-lg"><p>{text}</p></div>'


# ───────────────────────── page parts ─────────────────────────
I_BARS = icon("M16 132h416c8.837 0 16-7.163 16-16V76c0-8.837-7.163-16-16-16H16C7.163 60 0 67.163 0 76v40c0 8.837 7.163 16 16 16zm0 160h416c8.837 0 16-7.163 16-16v-40c0-8.837-7.163-16-16-16H16c-8.837 0-16 7.163-16 16v40c0 8.837 7.163 16 16 16zm0 160h416c8.837 0 16-7.163 16-16v-40c0-8.837-7.163-16-16-16H16c-8.837 0-16 7.163-16 16v40c0 8.837 7.163 16 16 16z", "0 0 448 512")
PHASE_OF = {u["n"]: u["cat"] for u in usecases}
UC = {u["n"]: u for u in usecases}
ORDER = list(dict.fromkeys(u["cat"] for u in usecases))          # phases in page order
BENEFITS_OF = {u["n"]: [t for t, d, us in BENEFITS if u["n"] in us] for u in usecases}

def link(text, route, cls=""):
    return f'<a href="#/{route}" class="{cls}">{text}</a>'

def uc_chip(n):
    return f'<a class="pqc-chip" href="#/uc/{n}" title="{UC[n]["ctitle"]}">{n}</a>'

def card(head, ttl, body, foot="", cls=""):
    h = f'<div class="pf-v6-c-card__header"><div class="pf-v6-c-card__header-main">{head}</div></div>' if head else ""
    f = f'<div class="pf-v6-c-card__footer">{foot}</div>' if foot else ""
    return (f'<div class="pf-v6-c-card pqc-full {cls}">{h}<div class="pf-v6-c-card__title"><h3 class="pf-v6-c-card__title-text">{ttl}</h3></div>'
            f'<div class="pf-v6-c-card__body">{body}</div>{f}</div>')

def fix_links(h):  # anchors that pointed inside classic.html
    return h.replace('href="#numbers"', 'href="#/reference"')

def view(name, inner, title_):
    return f'<div class="pqc-view" data-view="{name}" data-title="{title_}" hidden>{inner}</div>'

# ── Overview ──
why = [w for w in WHY if w[0].startswith("Why")]
what = [w for w in WHY if w[0].startswith("What")]
def recap_col(tag, items, ico):
    return (f'<div class="pqc-recap"><div class="pqc-recap-tag">{fa(ico)}{tag}</div>'
            + "".join(f'<div class="pqc-recap-item"><h3>{t}</h3><p>{d}</p></div>' for k, t, d in items) + '</div>')
how = (f'<div class="pqc-recap"><div class="pqc-recap-tag">{fa("route")}How</div><ol class="pqc-steps">'
       + "".join(f'<li><a href="#/uc/{n}"><strong>{fa(PHASE_ICON[name], "pqc-step-ico")}{name}</strong><span>{desc}</span><em>{ucs}</em></a></li>'
                 for n, num, name, desc, ucs in PHASES) + '</ol></div>')
benefit_cards = "".join(
    card("", f'<span class="pqc-benefit-ico">{fa(BENEFIT_ICON[i])}</span>{t}', d,
         '<span class="pqc-muted">Shown in</span> ' + "".join(uc_chip(u) for u in us), "pqc-benefit")
    for i, (t, d, us) in enumerate(BENEFITS))
glance_rows = "".join(
    f'<tr class="pf-v6-c-table__tr pqc-row-link" data-href="#/uc/{u["n"]}">'
    f'<td class="pf-v6-c-table__td" data-label="#"><span class="pqc-num">{u["n"]}</span></td>'
    f'<td class="pf-v6-c-table__td" data-label="Use case"><a href="#/uc/{u["n"]}"><strong>{u["ctitle"]}</strong></a></td>'
    f'<td class="pf-v6-c-table__td" data-label="Phase">{label(u["cat"], CAT_COLOR[u["cat"]], ico=fa(PHASE_ICON[u["cat"]]))}</td>'
    f'<td class="pf-v6-c-table__td" data-label="What it shows"><span>{u["short"]}</span></td>'
    f'<td class="pf-v6-c-table__td pqc-proves-cell" data-label="Proves"><span>{I_CHECK} {u["proves"]}</span></td></tr>'
    for u in usecases)
glance = ('<table class="pf-v6-c-table pf-m-compact pf-m-grid-md pqc-glance" role="grid" aria-label="Use cases">'
          '<thead class="pf-v6-c-table__thead"><tr class="pf-v6-c-table__tr">'
          + "".join(f'<th class="pf-v6-c-table__th" scope="col">{c}</th>' for c in ("#", "Use case", "Phase", "What it shows", "Proves"))
          + f'</tr></thead><tbody class="pf-v6-c-table__tbody">{glance_rows}</tbody></table>')
overview = (
    '<div class="pqc-hero"><h1>Post-Quantum Cryptography on <span>RHEL 10</span></h1>'
    f'<p>{HERO}</p><div class="pqc-pills">'
    '<span class="pqc-pill">RHEL <b>10.3</b></span><span class="pqc-pill">OpenSSL <b>3.5.9</b></span><span class="pqc-pill">OpenSSH <b>9.9p1</b></span>'
    '<span class="pqc-pill">FIPS <b>203</b> · <b>204</b> · <b>205</b></span><span class="pqc-pill">UBI <b>10</b></span><span class="pqc-pill">Ansible <b>System Roles</b></span></div>'
    '<div class="pqc-hero-actions">'
    f'<a class="pf-v6-c-button pf-m-primary" href="#/prerequisites"><span class="pf-v6-c-button__icon pf-m-start">{fa("rocket")}</span><span class="pf-v6-c-button__text">Get started</span></a>'
    f'<a class="pf-v6-c-button pf-m-secondary pqc-hero-secondary" href="#/uc/1"><span class="pf-v6-c-button__icon pf-m-start">{fa("layer-group")}</span><span class="pf-v6-c-button__text">Browse the use cases</span></a></div></div>'
    + section(title(ti("compass") + "Why, what and how", extra=" pf-v6-u-mb-sm") + lead("The risk, the answer RHEL ships today, and a path to get there.")
              + f'<div class="pqc-recap-grid">{recap_col("Why", why, "triangle-exclamation")}{recap_col("What", what, "lightbulb")}{how}</div>', "why")
    + section(title(ti("award") + "Benefits", extra=" pf-v6-u-mb-sm") + lead("What the use cases prove, grouped by outcome.")
              + f'<div class="pf-v6-l-gallery pf-m-gutter pqc-gallery-3">{benefit_cards}</div>', "benefits", secondary=True)
    + section(title(ti("table-list") + f"The {N} use cases at a glance", extra=" pf-v6-u-mb-sm")
              + lead("Each one is a standalone script, in migration order. Select a row for commands, real output and takeaways.") + glance, "glance")
    + section(title(ti("list-ol") + "Migration checklist", extra=" pf-v6-u-mb-sm") + lead("Six steps to start with, whatever the size of the estate.")
              + '<ol class="pqc-checklist">' + "".join(f"<li><span>{c}</span></li>" for c in checklist) + "</ol>", "checklist", secondary=True))

# ── Prerequisites ──
def status(k):
    return (label("Required", "red", ico=fa("circle-exclamation")) if k == "req" else
            label("Optional", "grey", ico=fa("circle-plus")) if k == "opt" else label("Recommended", "blue", ico=fa("thumbs-up")))
pre_rows = "".join(
    f'<tr class="pf-v6-c-table__tr"><td class="pf-v6-c-table__td" data-label="Requirement"><strong>{w}</strong></td>'
    f'<td class="pf-v6-c-table__td" data-label="Status">{status(k)}</td>'
    f'<td class="pf-v6-c-table__td" data-label="Details"><span>{d}</span></td>'
    f'<td class="pf-v6-c-table__td pqc-uses" data-label="Use cases">{u}</td></tr>'
    for w, k, d, u in prereqs)
prereq_table = (
    '<div class="pqc-prereq-wrap"><table class="pf-v6-c-table pf-m-grid-md pqc-prereq" role="grid" aria-label="Prerequisites">'
    '<thead class="pf-v6-c-table__thead"><tr class="pf-v6-c-table__tr">'
    + "".join(f'<th class="pf-v6-c-table__th" scope="col">{c}</th>' for c in ("Requirement", "Status", "Details", "Use cases"))
    + f'</tr></thead><tbody class="pf-v6-c-table__tbody">{pre_rows}</tbody></table></div>')
settings = table(["Variable", "Default", "Purpose"],
    [["<code>DEMO_AUTO</code>", "<code>0</code>", "<code>1</code> skips the pauses"], ["<code>WORKDIR</code>", "<code>/tmp/pqc-demo</code>", "Keys, certificates, captures"],
     ["<code>TLS_PORT</code>", "<code>4433</code>", "Test TLS server port"], ["<code>APP_PORT</code>", "<code>10443</code>", "Containerized app port"],
     ["<code>FRONT_PORT</code>", "<code>11443</code>", "PQ front door port"], ["<code>SSH_TARGET</code>", "<code>localhost</code>", "SSH server for use case 5"],
     ["<code>TARGETS</code>", "<code>scan-targets.txt</code>", "Scanner endpoint list"], ["<code>SPEED_SECS</code>", "<code>2</code>", "Seconds per benchmark"]])
quick = code_block("""<span># the full demo, pausing between steps (press Enter)</span>
./run-all.sh

<span># rehearsal run with no pauses</span>
DEMO_AUTO=1 ./run-all.sh

<span># packet-level view (needs root, not part of run-all.sh)</span>
sudo -E ./11-wire-capture.sh""", "cmd")
prerequisites = (
    section(title(ti("list-check") + "Prerequisites", "3xl", "h1", " pf-v6-u-mb-sm") + lead(PRE_LEAD) + prereq_table
            + title(ti("download") + "Install and check", "lg", "h2", " pf-v6-u-mt-xl pf-v6-u-mb-sm") + code_block(pre_cmd, "cmd"))
    + section(title(ti("play") + "Quick start", "xl", "h2", " pf-v6-u-mb-sm") + lead("Run the whole demo in order, or any script on its own.") + quick
              + title(ti("gear") + "Settings", "lg", "h3", " pf-v6-u-mt-xl pf-v6-u-mb-sm") + settings
              + '<div class="pqc-nav pf-v6-u-mt-xl"><span></span>'
              + f'<a class="pf-v6-c-button pf-m-primary" href="#/uc/1"><span class="pf-v6-c-button__text">Start with use case 1</span><span class="pf-v6-c-button__icon pf-m-end">{I_RIGHT}</span></a></div>',
              secondary=True))

# ── Use cases ──
def uc_view(u):
    n, m = u["n"], u["meta"]
    crumbs = (f'<nav class="pf-v6-c-breadcrumb" aria-label="breadcrumb"><ol class="pf-v6-c-breadcrumb__list" role="list">'
              f'<li class="pf-v6-c-breadcrumb__item"><a class="pf-v6-c-breadcrumb__link" href="#/overview">Overview</a></li>'
              f'<li class="pf-v6-c-breadcrumb__item"><span class="pf-v6-c-breadcrumb__item-divider">{I_RIGHT}</span><a class="pf-v6-c-breadcrumb__link" href="#/uc/{n}">Use cases</a></li>'
              f'<li class="pf-v6-c-breadcrumb__item"><span class="pf-v6-c-breadcrumb__item-divider">{I_RIGHT}</span><span class="pf-v6-c-breadcrumb__link pf-m-current">{u["cat"]}</span></li></ol></nav>')
    head = (f'<div class="pqc-row pf-v6-u-mt-md pf-v6-u-mb-sm"><span class="pqc-num pqc-num-lg">{n}</span>{title(u["title"], "2xl", "h1")}</div>'
            f'<div class="pqc-row pf-v6-u-mb-lg">{label(u["cat"], CAT_COLOR[u["cat"]], ico=fa(PHASE_ICON[u["cat"]]))}'
            + "".join(label(b, "green", " pf-m-outline", ico=fa(BENEFIT_ICON[[x[0] for x in BENEFITS].index(b)])) for b in BENEFITS_OF[n]) + '</div>')
    DT_ICON = {"Shows": "eye", "Why it matters": "bullseye", "Run": "terminal"}
    dl = "".join(
        f'<div class="pf-v6-c-description-list__group"><dt class="pf-v6-c-description-list__term"><span class="pf-v6-c-description-list__text">{fa(DT_ICON.get(k, "circle-info"))}{k}</span></dt>'
        f'<dd class="pf-v6-c-description-list__description"><div class="pf-v6-c-description-list__text">{fix_links(v)}</div></dd></div>'
        for k, v in m.items())
    out = [crumbs, head, f'<div class="pqc-summary"><dl class="pf-v6-c-description-list pf-m-horizontal pqc-dl">{dl}</dl></div>']
    for b in u["blocks"]:
        k = b[0]
        if k == "label": out.append(f'<div class="pqc-label">{fa(label_icon(strip(b[1])))}{strip(b[1])}</div>')
        elif k in ("cmd", "out"): out.append(code_block(b[1], k))
        elif k == "p": out.append(f'<div class="pf-v6-c-content pf-v6-u-mb-sm"><p>{fix_links(b[1])}</p></div>')
        elif k == "say": out.append(f'<div class="pf-v6-u-mt-md">{alert("success", "Takeaway", fix_links(b[1][:1].upper() + b[1][1:]), I_CHECK)}</div>')
        elif k == "note": out.append(f'<div class="pf-v6-u-my-md">{alert("info", b[1].strip(), "", I_INFO)}</div>')
        elif k in ("svg", "img"): out.append(f'<div class="pqc-figure">{b[1]}</div>')
        elif k == "sub": out.append(f'<div class="pqc-sub">{title(label(b[1], "red") + " " + b[2], "lg", "h2", " pqc-row")}</div>')
    prev_ = (f'<a class="pf-v6-c-button pf-m-link" href="#/uc/{n-1}"><span class="pf-v6-c-button__icon pf-m-start">{I_LEFT}</span>'
             f'<span class="pf-v6-c-button__text">{n-1}. {UC[n-1]["ctitle"]}</span></a>') if n > 1 else \
            f'<a class="pf-v6-c-button pf-m-link" href="#/prerequisites"><span class="pf-v6-c-button__icon pf-m-start">{I_LEFT}</span><span class="pf-v6-c-button__text">Prerequisites</span></a>'
    next_ = (f'<a class="pf-v6-c-button pf-m-link" href="#/uc/{n+1}"><span class="pf-v6-c-button__text">{n+1}. {UC[n+1]["ctitle"]}</span>'
             f'<span class="pf-v6-c-button__icon pf-m-end">{I_RIGHT}</span></a>') if n < N else \
            f'<a class="pf-v6-c-button pf-m-link" href="#/reference"><span class="pf-v6-c-button__text">Reference</span><span class="pf-v6-c-button__icon pf-m-end">{I_RIGHT}</span></a>'
    out.append(f'<hr class="pf-v6-c-divider pf-v6-u-my-lg"><div class="pqc-nav">{prev_}{next_}</div>')
    return section("".join(out))

# ── Reference ──
sizes = table(["Algorithm", "Public key*", "Signature"],
    [["RSA-3072", "422", "384"], ["ECDSA P-256", "91", "71"], ["Ed25519", "44", "64"], ["ML-DSA-44", "1,334", "2,420"], ["ML-DSA-65", "1,974", "3,309"],
     ["ML-DSA-87", "2,614", "4,627"], ["SLH-DSA-SHA2-128s", "50", "7,856"], ["SLH-DSA-SHA2-128f", "50", "17,088"]], num=(1, 2), hl=lambda r: r[0][:3] in ("ML-", "SLH"))
speed = table(["Operation", "ops/s"],
    [["X25519 key agreement", "20,490"], ["ECDH P-256", "14,119"], ["ML-KEM-768 encaps", "22,004"], ["ML-KEM-768 decaps", "14,351"],
     ["RSA-3072 sign", "338"], ["ECDSA P-256 sign", "31,922"], ["ML-DSA-65 sign", "719"], ["ML-DSA-65 verify", "3,854"]], num=(1,), hl=lambda r: r[0].startswith("ML-"))
repo = table(["Path", "Description"],
    [["<code>run-all.sh</code>", "Runs use cases 1–10, 12, 13 in order (11 needs root)"], ["<code>01-…13-*.sh</code>", "One script per use case, in migration order"],
     ["<code>lib.sh</code>", "Shared helpers, fleet and app setup"], ["<code>scan-targets.txt</code>", "Scanner endpoints: replace with your own"],
     ["<code>fleet/</code>", "Simulated fleet image, PQ-ONLY subpolicy, Ansible inventory and playbooks"],
     ["<code>frontdoor/</code>", "nginx configs for the legacy app and the PQ front door"],
     ["<code>app/</code>", "Quantum-Safe Check app: Containerfile, nginx config, entrypoint, page"],
     ["<code>docs/</code>", "Classic page, this page, and its generator"]])
reference = (
    section(title(ti("book") + "Reference", "3xl", "h1", " pf-v6-u-mb-sm") + lead("Measured on the RHEL 10.3 lab VM (x86-64-v3, OpenSSL 3.5.9). Single core, indicative only.")
            + '<div class="pf-v6-l-grid pf-m-gutter">'
            + f'<div class="pf-v6-l-grid__item pf-m-6-col-on-lg">{card("", ti("weight-scale") + "Sizes (bytes)", sizes + "<div class=\'pf-v6-c-content pf-v6-u-mt-sm\'><small>* DER SubjectPublicKeyInfo, including encoding overhead.</small></div>")}</div>'
            + f'<div class="pf-v6-l-grid__item pf-m-6-col-on-lg">{card("", ti("gauge-high") + "Speed (operations / second)", speed)}</div></div>')
    + section(title(ti("folder-tree") + "What's in the repository", "xl", "h2", " pf-v6-u-mb-md") + repo
              + '<div class="pf-v6-u-mt-xl">' + alert("info", "Caveats",
                  "Written for RHEL 10.1+ (on 10.0, PQC was a Technology Preview via <code>oqsprovider</code> and the <code>TEST-PQ</code> subpolicy). "
                  "Results were captured in non-FIPS mode; check the RHEL 10.3 release notes for the algorithms allowed in FIPS mode. "
                  "Containers use the crypto policy shipped in the <em>image</em>, not the host's. "
                  "Timelines mentioned on this site are indicative: check the current guidance for your sector.", I_INFO) + '</div>', secondary=True))

views = (view("overview", overview, "Overview") + view("prerequisites", prerequisites, "Prerequisites")
         + "".join(view(f'uc{u["n"]}', uc_view(u), f'{u["n"]}. {u["ctitle"]}') for u in usecases)
         + view("reference", reference, "Reference"))

# ── Sidebar navigation: Overview, Prerequisites, Use cases > phase > use case, Reference ──
def nav_link(text, route, extra="", ico=""):
    i = f'<span class="pf-v6-c-nav__link-icon">{fa(ico)}</span>' if ico else ""
    return (f'<li class="pf-v6-c-nav__item"><a href="#/{route}" class="pf-v6-c-nav__link" data-route="{route.replace("/", "")}">'
            f'{i}<span class="pf-v6-c-nav__link-text">{extra}{text}</span></a></li>')
def nav_group(text, inner, gid, expanded=False, ico=""):
    e = "true" if expanded else "false"
    i = f'<span class="pf-v6-c-nav__link-icon">{ico}</span>' if ico else ""
    return (f'<li class="pf-v6-c-nav__item pf-m-expandable{" pf-m-expanded" if expanded else ""}">'
            f'<button class="pf-v6-c-nav__link" aria-expanded="{e}" id="{gid}">{i}<span class="pf-v6-c-nav__link-text">{text}</span>'
            f'<span class="pf-v6-c-nav__toggle"><span class="pf-v6-c-nav__toggle-icon">{I_RIGHT}</span></span></button>'
            f'<section class="pf-v6-c-nav__subnav" aria-labelledby="{gid}"{"" if expanded else " hidden"}>'
            f'<ul class="pf-v6-c-nav__list" role="list">{inner}</ul></section></li>')
phase_groups = "".join(
    nav_group(p,
              "".join(nav_link(u["ctitle"], f'uc/{u["n"]}', f'<span class="pqc-nav-n">{u["n"]}</span>') for u in usecases if u["cat"] == p),
              f'nav-{re.sub(r"[^a-z]", "", p.lower())}', ico=fa(PHASE_ICON[p], f"pqc-ico-{CAT_COLOR[p]}"))
    for p in ORDER)
nav = (f'<nav class="pf-v6-c-nav" aria-label="Global"><ul class="pf-v6-c-nav__list" role="list">'
       + nav_link("Overview", "overview", ico="house") + nav_link("Prerequisites", "prerequisites", ico="list-check")
       + nav_group("Use cases", phase_groups, "nav-usecases", expanded=True, ico=fa("layer-group"))
       + nav_link("Reference", "reference", ico="book") + '</ul></nav>')

body = f"""
<div class="pf-v6-c-page">
  <header class="pf-v6-c-masthead">
    <div class="pf-v6-c-masthead__main">
      <span class="pf-v6-c-masthead__toggle">
        <button class="pf-v6-c-button pf-m-plain" type="button" id="nav-toggle" aria-label="Global navigation" aria-expanded="true">
          <span class="pf-v6-c-button__icon">{I_BARS}</span></button>
      </span>
      <div class="pf-v6-c-masthead__brand">
        <a class="pf-v6-c-masthead__logo pqc-brand" href="#/overview"><span class="pqc-red">RHEL 10</span>&nbsp;&middot; Post-Quantum Cryptography</a>
      </div>
    </div>
    <div class="pf-v6-c-masthead__content">
      <div class="pf-v6-c-toolbar pf-m-static pf-m-full-height">
        <div class="pf-v6-c-toolbar__content"><div class="pf-v6-c-toolbar__content-section">
          <div class="pf-v6-c-toolbar__group pf-m-align-end">
            <div class="pf-v6-c-toolbar__item">
              <a class="pf-v6-c-button pf-m-plain pqc-gh" href="{REPO_URL}" aria-label="Source on GitHub" title="Source on GitHub">
                <span class="pf-v6-c-button__icon">{fa("github", style="brands")}</span></a>
            </div>
            <div class="pf-v6-c-toolbar__item">
              <div class="pf-v6-c-toggle-group pf-m-compact" role="group" aria-label="Theme">
                <div class="pf-v6-c-toggle-group__item"><button class="pf-v6-c-toggle-group__button" type="button" data-theme="light" aria-label="Light theme" title="Light theme"><span class="pf-v6-c-toggle-group__icon">{fa("sun")}</span></button></div>
                <div class="pf-v6-c-toggle-group__item"><button class="pf-v6-c-toggle-group__button pf-m-selected" type="button" data-theme="dark" aria-label="Dark theme" title="Dark theme"><span class="pf-v6-c-toggle-group__icon">{fa("moon")}</span></button></div>
              </div>
            </div>
          </div>
        </div></div>
      </div>
    </div>
  </header>
  <div class="pf-v6-c-page__sidebar pf-m-expanded" id="sidebar">
    <div class="pf-v6-c-page__sidebar-body">{nav}</div>
  </div>
  <div class="pf-v6-c-page__main-container">
  <main class="pf-v6-c-page__main" tabindex="-1" id="main">
    <div class="pf-v6-c-banner pf-m-warning pqc-banner">Provided as-is for <strong>testing and demonstration purposes only</strong>. Not officially supported.
      No guarantees regarding functionality, reliability or suitability. <strong>Use at your own risk.</strong></div>
    {views}
    <section class="pf-v6-c-page__main-section"><div class="pqc-footer">{fa("github", style="brands")} <a href="{REPO_URL}">Source on GitHub</a> &middot; Built with PatternFly 6 and Font Awesome &middot; No build step</div></section>
  </main>
  </div>
</div>
"""

CSS = """
    .pqc-container { max-width: 1140px; margin: 0 auto; width: 100%; }
    .pf-v6-c-page__main-container, .pf-v6-c-page__main, .pqc-view, .pqc-container, .pf-v6-c-page__main-body { min-width: 0; }
    .pf-v6-c-code-block { max-width: 100%; }
    .pf-v6-c-code-block__content { overflow-x: auto; }
    .pqc-brand { font-weight: 700; font-size: 1.05rem; color: var(--pf-t--global--text--color--regular); text-decoration: none; white-space: nowrap;
                 width: auto; max-width: none; padding-right: 1.25rem; border-right: 2px solid #ee0000; line-height: 1.5rem; }
    .pf-v6-c-masthead__brand { width: auto; max-width: none; }
    /* black top bar and sidebar in both themes */
    .pf-v6-c-masthead { --pf-v6-c-masthead--BackgroundColor: #0f0f0f; background-color: #0f0f0f; color: #fff; border-bottom: 3px solid #ee0000; }
    .pf-v6-c-masthead .pqc-brand { color: #fff; }
    .pf-v6-c-masthead .pf-v6-c-button.pf-m-plain { --pf-v6-c-button--m-plain--Color: #d2d2d2; --pf-v6-c-button--m-plain--hover--Color: #fff;
                                                   --pf-v6-c-button--m-plain--hover--BackgroundColor: #262626; color: #d2d2d2; }
    .pf-v6-c-masthead .pf-v6-c-toggle-group {
      --pf-v6-c-toggle-group__button--BackgroundColor: #1f1f1f; --pf-v6-c-toggle-group__button--Color: #a3a3a3;
      --pf-v6-c-toggle-group__button--hover--BackgroundColor: #2b2b2b; --pf-v6-c-toggle-group__button--hover--Color: #fff;
      --pf-v6-c-toggle-group__button--m-selected--BackgroundColor: #3a0d0d; --pf-v6-c-toggle-group__button--m-selected--Color: #fff;
      --pf-v6-c-toggle-group__button--before--BorderColor: #3c3f42; --pf-v6-c-toggle-group__button--m-selected--before--BorderColor: #ee0000; }
    .pf-v6-c-masthead .pf-v6-c-button.pf-m-plain { color: #d2d2d2 !important; background: transparent !important; }
    .pf-v6-c-masthead .pf-v6-c-button.pf-m-plain:hover { color: #fff !important; background: #262626 !important; }
    .pf-v6-c-masthead .pf-v6-c-toggle-group__button { background: #1f1f1f !important; color: #a3a3a3 !important; }
    .pf-v6-c-masthead .pf-v6-c-toggle-group__button:hover { color: #fff !important; }
    .pf-v6-c-masthead .pf-v6-c-toggle-group__button.pf-m-selected { background: #3a0d0d !important; color: #fff !important; }
    .pf-v6-c-masthead .pf-v6-c-button__icon, .pf-v6-c-masthead .pf-v6-c-toggle-group__icon,
    .pf-v6-c-masthead i, .pf-v6-c-masthead svg { color: inherit !important; fill: currentColor; }
    .pf-v6-c-masthead .pf-v6-c-toggle-group__button::before, .pf-v6-c-masthead .pf-v6-c-toggle-group__button::after { border-color: #3c3f42 !important; }
    .pf-v6-c-masthead .pf-v6-c-toggle-group__button.pf-m-selected::after { border-color: #ee0000 !important; }
    .pf-v6-c-masthead .pf-v6-c-toggle-group__button.pf-m-selected::before { border-color: #ee0000 !important; }
    .pf-v6-c-page__sidebar { --pf-v6-c-page__sidebar--BackgroundColor: #0f0f0f; background-color: #0f0f0f; }
    .pf-v6-c-page__sidebar .pf-v6-c-nav {
      --pf-v6-c-nav__link--Color: #c7c7c7; --pf-v6-c-nav__link--hover--Color: #fff; --pf-v6-c-nav__link--hover--BackgroundColor: #1f1f1f;
      --pf-v6-c-nav__link--m-current--Color: #fff; --pf-v6-c-nav__link--m-current--BackgroundColor: #2a1010;
      --pf-v6-c-nav__link--BorderColor: transparent;
      --pf-v6-c-nav__link-icon--Color: #8a8d90; --pf-v6-c-nav__link-icon--hover--Color: #fff; --pf-v6-c-nav__link--m-current__link-icon--Color: #ee0000;
      --pf-v6-c-nav__item--accent--color: #ee0000; color: #c7c7c7; }
    .pf-v6-c-page__sidebar .pf-v6-c-nav__toggle { color: #8a8d90; }
    .pqc-red { color: #ee0000; }
    .pqc-banner { text-align: center; white-space: normal; }
    /* sidebar */
    .pf-v6-c-nav__link .pqc-nav-n { display: inline-flex; justify-content: center; min-width: 1.4rem; margin-right: 0.5rem; font-size: 0.75rem;
                                    font-weight: 700; color: #ee0000; }
    .pqc-ti { color: #ee0000; margin-right: 0.55rem; }
    .pqc-recap-tag .fa-solid, .pqc-label .fa-solid { margin-right: 0.45rem; }
    .pqc-dl .pf-v6-c-description-list__text .fa-solid { margin-right: 0.4rem; }
    .pqc-step-ico { color: #ee0000; margin-right: 0.45rem; width: 1.1em; }
    .pqc-ico-blue { color: #73bcf7 !important; } .pqc-ico-green { color: #87bb62 !important; } .pqc-ico-purple { color: #b2a3ff !important; }
    .pqc-ico-orange { color: #f5921b !important; } .pqc-ico-teal { color: #63bdbd !important; } .pqc-ico-grey { color: #a3a3a3 !important; }
    .pqc-benefit-ico .fa-solid { font-size: 1.1rem; width: 1.3em; text-align: center; }
    .pqc-footer a { color: inherit; text-decoration: underline; }
    .pqc-dot { display: inline-block; width: 0.55rem; height: 0.55rem; border-radius: 50%; margin-right: 0.55rem; vertical-align: middle; }
    .pqc-dot-blue { background: var(--pf-t--global--color--nonstatus--blue--default, #4394e5); }
    .pqc-dot-green { background: var(--pf-t--global--color--nonstatus--green--default, #87bb62); }
    .pqc-dot-purple { background: var(--pf-t--global--color--nonstatus--purple--default, #876fd4); }
    .pqc-dot-orange { background: var(--pf-t--global--color--nonstatus--orange--default, #f5921b); }
    .pqc-dot-teal { background: var(--pf-t--global--color--nonstatus--teal--default, #37a3a3); }
    .pqc-dot-grey { background: var(--pf-t--global--color--nonstatus--gray--default, #a3a3a3); }
    .pf-v6-c-nav__link.pf-m-current .pqc-nav-n { color: inherit; }
    /* hero */
    .pqc-hero { background: linear-gradient(135deg, #151515 0%, #1f1f1f 60%, #2a0b0b 100%); color: #fff; text-align: center; padding: 3.5rem 1.5rem 3rem; }
    .pqc-hero h1 { font-family: var(--pf-t--global--font--family--heading); font-size: 2.5rem; font-weight: 700; letter-spacing: -0.02em; margin-bottom: 1rem; }
    .pqc-hero h1 span { color: #ee0000; }
    .pqc-hero p { color: #d2d2d2; max-width: 720px; margin: 0 auto; font-size: 1.1rem; }
    .pqc-pills { margin-top: 1.5rem; display: flex; gap: 0.5rem; justify-content: center; flex-wrap: wrap; }
    .pqc-pill { font-family: var(--pf-t--global--font--family--mono); font-size: 0.8rem; padding: 0.25rem 0.8rem; border: 1px solid #4d4d4d; border-radius: 100px; color: #d2d2d2; }
    .pqc-pill b { color: #87bb62; font-weight: 500; }
    .pqc-hero-actions { margin-top: 1.75rem; display: flex; gap: 0.75rem; justify-content: center; flex-wrap: wrap; }
    .pqc-hero .pf-v6-c-button.pf-m-primary { --pf-v6-c-button--m-primary--BackgroundColor: #ee0000; --pf-v6-c-button--m-primary--hover--BackgroundColor: #be0000;
      --pf-v6-c-button--m-primary--Color: #fff; --pf-v6-c-button--m-primary--hover--Color: #fff; color: #fff; }
    .pqc-hero-secondary { --pf-v6-c-button--m-secondary--Color: #fff; --pf-v6-c-button--m-secondary--BorderColor: #8a8d90;
                          --pf-v6-c-button--m-secondary--hover--Color: #fff; --pf-v6-c-button--m-secondary--hover--BorderColor: #fff; }
    /* why / what / how */
    .pqc-recap-grid { display: grid; grid-template-columns: 1fr 1fr 1.15fr; gap: 1.25rem; }
    @media (max-width: 1100px) { .pqc-recap-grid { grid-template-columns: 1fr; } }
    .pqc-recap { border: 1px solid var(--pf-t--global--border--color--default); border-top: 4px solid #ee0000; border-radius: var(--pf-t--global--border--radius--medium);
                 padding: 1.25rem 1.4rem; background: var(--pf-t--global--background--color--primary--default); }
    .pqc-recap-tag { font-size: 0.8rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.1em; color: #ee0000; margin-bottom: 0.75rem; }
    .pqc-recap-item + .pqc-recap-item { margin-top: 1rem; padding-top: 1rem; border-top: 1px solid var(--pf-t--global--border--color--default); }
    .pqc-recap-item h3 { font-weight: 700; margin-bottom: 0.35rem; color: var(--pf-t--global--text--color--regular); }
    .pqc-recap-item p { font-size: 0.9rem; color: var(--pf-t--global--text--color--subtle); }
    .pqc-recap code, .pf-v6-c-content code, .pf-v6-c-table code, .pf-v6-c-description-list code, .pf-v6-c-alert code, .pf-v6-c-card__body code {
      font-family: var(--pf-t--global--font--family--mono); font-size: 0.85em; padding: 0.05rem 0.35rem; border-radius: 4px;
      background: var(--pf-t--global--background--color--tertiary--default, rgba(127,127,127,0.15)); }
    .pqc-steps { list-style: none; counter-reset: st; padding: 0; margin: 0; }
    .pqc-steps li { counter-increment: st; position: relative; padding-left: 2.4rem; }
    .pqc-steps li + li { margin-top: 0.35rem; }
    .pqc-steps li::before { content: counter(st); position: absolute; left: 0; top: 0.55rem; width: 1.6rem; height: 1.6rem; border-radius: 50%;
                            background: #ee0000; color: #fff; font-weight: 700; font-size: 0.8rem; display: flex; align-items: center; justify-content: center; }
    .pqc-steps li:not(:last-child)::after { content: ''; position: absolute; left: 0.78rem; top: 2.25rem; bottom: -0.5rem; width: 2px; background: rgba(238,0,0,0.35); }
    .pqc-steps a { display: block; padding: 0.45rem 0.6rem; border-radius: 6px; color: inherit; text-decoration: none; }
    .pqc-steps a:hover { background: var(--pf-t--global--background--color--secondary--default); }
    .pqc-steps strong { display: block; color: var(--pf-t--global--text--color--regular); }
    .pqc-steps span { display: block; font-size: 0.85rem; color: var(--pf-t--global--text--color--subtle); }
    .pqc-steps em { font-style: normal; font-size: 0.75rem; font-weight: 700; color: var(--pf-t--global--icon--color--status--success--default); }
    /* benefits */
    .pqc-gallery-3 { --pf-v6-l-gallery--GridTemplateColumns--min: 300px; }
    .pqc-full { height: 100%; }
    .pqc-benefit { border-left: 4px solid var(--pf-t--global--icon--color--status--success--default); }
    .pqc-benefit .pf-v6-c-card__title-text { display: flex; gap: 0.5rem; align-items: flex-start; }
    .pqc-benefit-ico { color: var(--pf-t--global--icon--color--status--success--default); display: inline-flex; margin-top: 0.2rem; }
    .pqc-muted { font-size: 0.8rem; color: var(--pf-t--global--text--color--subtle); margin-right: 0.25rem; }
    .pqc-chip { display: inline-flex; align-items: center; justify-content: center; width: 1.6rem; height: 1.6rem; margin-right: 0.3rem; border-radius: 50%;
                background: #ee0000; color: #fff !important; font-size: 0.75rem; font-weight: 700; text-decoration: none !important; }
    .pqc-chip:hover { background: #be0000; }
    /* tables */
    .pqc-num { display: inline-flex; align-items: center; justify-content: center; width: 1.75rem; height: 1.75rem; border-radius: 50%;
               background: #ee0000; color: #fff; font-weight: 700; font-size: 0.85rem; flex-shrink: 0; }
    .pqc-num-lg { width: 2.4rem; height: 2.4rem; font-size: 1.1rem; }
    .pqc-row-link { cursor: pointer; }
    .pqc-row-link:hover { background: var(--pf-t--global--background--color--secondary--hover, rgba(127,127,127,0.08)); }
    .pqc-glance a { color: var(--pf-t--global--text--color--regular); text-decoration: none; }
    .pqc-proves-cell { color: var(--pf-t--global--icon--color--status--success--default); font-weight: 600; }
    .pqc-num-col { text-align: right !important; font-family: var(--pf-t--global--font--family--mono); }
    .pqc-pq { color: var(--pf-t--global--text--color--status--success--default); font-weight: 700; }
    .pqc-prereq-wrap { border: 1px solid var(--pf-t--global--border--color--default); border-top: 3px solid #ee0000;
                       border-radius: var(--pf-t--global--border--radius--medium); overflow: hidden; }
    .pqc-prereq .pf-v6-c-table__thead .pf-v6-c-table__th { background: var(--pf-t--global--background--color--secondary--default); }
    .pqc-prereq .pf-v6-c-table__th, .pqc-prereq .pf-v6-c-table__td { vertical-align: middle; }
    .pqc-prereq .pf-v6-c-table__tbody .pf-v6-c-table__tr:nth-child(even) { background: var(--pf-t--global--background--color--secondary--default); }
    .pqc-uses { font-family: var(--pf-t--global--font--family--mono); }
    @media (min-width: 768px) {
      .pqc-prereq .pf-v6-c-table__td + .pf-v6-c-table__td, .pqc-prereq .pf-v6-c-table__th + .pf-v6-c-table__th { border-left: 1px solid var(--pf-t--global--border--color--default); }
      .pqc-prereq td:first-child { white-space: nowrap; }
      .pqc-uses { white-space: nowrap !important; width: 7rem; }
      .pqc-proves-cell { white-space: nowrap; }
    }
    @media (max-width: 767px) {
      .pqc-brand { font-size: 0.9rem; border-right: 0; padding-right: 0; }
      .pqc-hero { padding: 2.5rem 1rem 2rem; }
      .pqc-hero h1 { font-size: 1.8rem; }
      .pqc-dl .pf-v6-c-description-list__group { display: block; }
      .pqc-dl .pf-v6-c-description-list__description { margin-top: 0.2rem; }
    }
    /* checklist */
    .pqc-checklist { counter-reset: ck; list-style: none; display: grid; gap: 0.6rem; padding: 0; }
    .pqc-checklist li { counter-increment: ck; display: flex; gap: 0.75rem; align-items: baseline; }
    .pqc-checklist li::before { content: counter(ck); flex-shrink: 0; width: 1.6rem; height: 1.6rem; border-radius: 50%; background: #ee0000; color: #fff;
                                font-weight: 700; font-size: 0.8rem; display: inline-flex; align-items: center; justify-content: center; }
    /* use case pages */
    .pqc-row { display: flex; align-items: center; gap: 0.6rem; flex-wrap: wrap; }
    .pqc-summary { background: var(--pf-t--global--background--color--secondary--default); border-radius: var(--pf-t--global--border--radius--medium);
                   padding: 1rem 1.25rem; margin-bottom: 1.25rem; }
    .pqc-dl { --pf-v6-c-description-list--m-horizontal__term--width: 9rem; --pf-v6-c-description-list--RowGap: 0.75rem; }
    .pqc-dl .pf-v6-c-description-list__term .pf-v6-c-description-list__text { color: #ee0000; text-transform: uppercase; font-size: 0.75rem; letter-spacing: 0.06em; }
    .pqc-dl .pf-v6-c-description-list__group:nth-child(2) .pf-v6-c-description-list__description { font-weight: 600; }
    .pqc-label { font-size: 0.72rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em; color: var(--pf-t--global--text--color--subtle); margin: 1.25rem 0 0.4rem; }
    .pf-v6-c-code-block { margin-bottom: 0.5rem; }
    .pqc-cmd { position: relative; }
    .pqc-cmd .pf-v6-c-code-block__header { position: absolute; top: 0.35rem; right: 0.35rem; padding: 0; border: 0; background: none; z-index: 1; }
    .pqc-cmd .pf-v6-c-code-block__header::after { display: none; }
    .pqc-cmd .pf-v6-c-code-block__content { padding-right: 3rem; }
    .pf-v6-c-code-block__pre { white-space: pre; overflow-x: auto; }
    .pqc-cmd .pf-v6-c-code-block__code span { opacity: 0.6; }
    .pqc-out .pq { color: var(--pf-t--global--text--color--status--success--default); font-weight: 700; }
    .pqc-out .bad { color: var(--pf-t--global--text--color--status--danger--default); font-weight: 700; }
    .pqc-out .script { color: var(--pf-t--global--text--color--subtle); font-weight: 400; }
    .pqc-figure svg { width: 100%; max-width: 860px; display: block; margin: 1rem auto; }
    .pqc-figure img { width: 100%; max-width: 640px; display: block; margin: 0.5rem 0 1rem; border-radius: 8px; border: 1px solid var(--pf-t--global--border--color--default); }
    .pf-v6-theme-dark .pqc-figure svg { background: #f5f5f5; border-radius: 8px; padding: 0.75rem; }
    .pqc-sub { margin-top: 2rem; padding-top: 1.25rem; border-top: 1px solid var(--pf-t--global--border--color--default); }
    .pqc-sub h2 { margin-bottom: 0.6rem; }
    .pqc-nav { display: flex; justify-content: space-between; gap: 1rem; flex-wrap: wrap; }
    .pqc-footer { text-align: center; font-size: 0.875rem; color: var(--pf-t--global--text--color--subtle); }
    .pqc-copy.pqc-copied { color: var(--pf-t--global--icon--color--status--success--default); }
"""

JS = """
  (function () {
    var $ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
    var sidebar = document.getElementById('sidebar'), toggle = document.getElementById('nav-toggle');
    var narrow = function () { return window.matchMedia('(max-width: 1199px)').matches; };

    function setSidebar(open) {
      sidebar.classList.toggle('pf-m-expanded', open);
      sidebar.classList.toggle('pf-m-collapsed', !open);
      toggle.setAttribute('aria-expanded', open);
    }
    toggle.addEventListener('click', function () { setSidebar(!sidebar.classList.contains('pf-m-expanded')); });
    if (narrow()) setSidebar(false);

    function expand(item, open) {
      item.classList.toggle('pf-m-expanded', open);
      var btn = item.querySelector(':scope > button'), sub = item.querySelector(':scope > .pf-v6-c-nav__subnav');
      if (btn) btn.setAttribute('aria-expanded', open);
      if (sub) sub.hidden = !open;
    }
    $('.pf-v6-c-nav__item.pf-m-expandable > button').forEach(function (b) {
      b.addEventListener('click', function () { var it = b.parentElement; expand(it, !it.classList.contains('pf-m-expanded')); });
    });

    // Router: #/overview, #/prerequisites, #/uc/7, #/reference (old #uc7 links still work)
    function route() {
      var h = location.hash.replace(/^#\\/?/, ''), m = h.match(/^uc\\/?(\\d+)$/);
      var name = m ? 'uc' + m[1] : h;
      var target = document.querySelector('.pqc-view[data-view="' + name + '"]') || document.querySelector('.pqc-view[data-view="overview"]');
      name = target.dataset.view;
      $('.pqc-view').forEach(function (v) { v.hidden = v !== target; });
      $('[data-route]').forEach(function (a) {
        var on = a.dataset.route === name;
        a.classList.toggle('pf-m-current', on);
        if (on) { a.setAttribute('aria-current', 'page'); } else { a.removeAttribute('aria-current'); }
        if (on) { var p = a.closest('.pf-m-expandable'); while (p) { expand(p, true); p = p.parentElement.closest('.pf-m-expandable'); } }
      });
      document.title = target.dataset.title + ' · Post-Quantum Cryptography on RHEL 10';
      window.scrollTo(0, 0);
      var mc = document.querySelector('.pf-v6-c-page__main-container'); if (mc) mc.scrollTop = 0;
      var mn = document.getElementById('main'); if (mn) mn.scrollTop = 0;
      if (narrow()) setSidebar(false);
    }
    window.addEventListener('hashchange', route);
    route();

    // Whole table rows open their use case
    $('.pqc-row-link').forEach(function (r) {
      r.addEventListener('click', function (e) { if (!e.target.closest('a')) location.hash = r.dataset.href; });
    });

    // Light / dark theme (remembered, dark by default)
    function setTheme(t) {
      document.documentElement.classList.toggle('pf-v6-theme-dark', t === 'dark');
      $('[data-theme]').forEach(function (x) { x.classList.toggle('pf-m-selected', x.dataset.theme === t); x.setAttribute('aria-pressed', x.dataset.theme === t); });
      try { localStorage.setItem('pqc-theme', t); } catch (e) {}
    }
    $('[data-theme]').forEach(function (b) { b.addEventListener('click', function () { setTheme(b.dataset.theme); }); });
    var saved = null; try { saved = localStorage.getItem('pqc-theme'); } catch (e) {}
    setTheme(saved || 'dark');

    // Copy buttons on command blocks
    $('.pqc-copy').forEach(function (b) {
      b.addEventListener('click', function () {
        var text = b.closest('.pf-v6-c-code-block').querySelector('code').textContent;
        var done = function () { b.classList.add('pqc-copied'); b.title = 'Copied!'; setTimeout(function () { b.classList.remove('pqc-copied'); b.title = 'Copy to clipboard'; }, 1500); };
        if (navigator.clipboard) navigator.clipboard.writeText(text).then(done, done); else done();
      });
    });
  })();
"""

page = f"""<!DOCTYPE html>
<!-- Generated by gen-patternfly.py from classic.html: edit classic.html and re-run, do not edit by hand -->
<html lang="en" class="pf-v6-theme-dark">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Post-Quantum Cryptography on RHEL 10</title>
  <meta name="description" content="Hands-on post-quantum cryptography migration on RHEL 10: discover, protect, enforce, with real lab output.">
  <link rel="icon" type="image/svg+xml" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Cpath d='M32 4 L56 14 V32 C56 46 45 56 32 60 C19 56 8 46 8 32 V14 Z' fill='%23393f44'/%3E%3Ccircle cx='32' cy='32' r='5' fill='%23cc0000'/%3E%3Cellipse cx='32' cy='32' rx='16' ry='6' fill='none' stroke='%2300e676' stroke-width='2.5'/%3E%3Cellipse cx='32' cy='32' rx='16' ry='6' fill='none' stroke='%2300e676' stroke-width='2.5' transform='rotate(60 32 32)'/%3E%3Cellipse cx='32' cy='32' rx='16' ry='6' fill='none' stroke='%2300e676' stroke-width='2.5' transform='rotate(120 32 32)'/%3E%3C/svg%3E">
  <link rel="stylesheet" href="https://unpkg.com/@patternfly/patternfly@{PF}/patternfly.min.css">
  <link rel="stylesheet" href="https://unpkg.com/@patternfly/patternfly@{PF}/patternfly-addons.css">
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.7.2/css/all.min.css" crossorigin="anonymous" referrerpolicy="no-referrer">
  <script>try {{ if (localStorage.getItem('pqc-theme') === 'light') document.documentElement.classList.remove('pf-v6-theme-dark'); }} catch (e) {{}}</script>
  <style>{CSS}  </style>
</head>
<body>
{body}
<script>{JS}</script>
</body>
</html>
"""
(DOCS / "index.html").write_text(page)
print(f"wrote index.html ({len(page)//1024} KB, {N} use cases, {len(BENEFITS)} benefits)")
