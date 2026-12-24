"""Build the Prompts checker page: several articles, each with its review text and topic table.
Usage: build_checker.py <project_root> <out.html> <template.html>
"""
import html, json, re, sys, unicodedata
from pathlib import Path

root, out, tpl = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
ARTICLES = [  # id, tab label, folder; PDFs also: where the review starts and ends (regex on a line), shown sections
    dict(id="education", tab="Education (pilot)", folder="data/articles/education/10.1186_s41239-026-00625-6",
         start=r"Introduction$", end=r"Method$", shown="Introduction and Literature review"),
    dict(id="biology", tab="Biology", folder="data/articles/biology/10.1038_s41392-026-02916-w", shown="Introduction"),
    dict(id="physics", tab="Physics", folder="data/articles/physics/10.1007_s40820-026-02331-4", shown="Introduction"),
    dict(id="cs", tab="Computer science", folder="data/articles/computer-science/10.1016_j.aiia.2026.08.001",
         start=r"1\. Introduction$", end=r"2\. Material and methods$", shown="Introduction"),
    dict(id="psychology", tab="Psychology", folder="data/articles/psychology/10.1177_25152459261424724",
         start=r"Abstract$", end=r"Method$", shown="Abstract and introduction"),
    dict(id="mathematics", tab="Mathematics", folder="data/articles/mathematics/10.1142_s1664360726500281",
         start=r"1\. Introduction", end=r"2\. Preliminaries$", shown="Section 1 (introduction and related work)"),
    dict(id="puremath", tab="Pure mathematics", folder="data/articles/mathematics/10.33205_cma.1893230",
         start=r"1\.2\. Background on the Walsh system", end=r"Theorem 1\.3\. Suppose", shown="Background sections 1.2 and 1.3 (without the proofs)", by="Goginava and Mukhamedov",
         note=" Formulas are approximate; see the article for the exact ones.",
         cut=[(r"Proof\. \(a\)", r"Remark 1\.1\."), (r"Proof\. The norm", r"Condition \(1\.8\) was generalized")]),
]
GPT_ROWS = {  # mentor's GPT topics, only for the pilot article
    "education": [
        {"o": 1, "g": ["Generative AI, academic integrity, assessment, and authorship"]},
        {"o": 2, "g": ["The evolution of AI applications in higher education"]},
        {"o": 3, "g": ["Generative AI adoption, benefits, and risks in higher education", "Student attitudes and ambivalence toward generative AI"]},
        {"o": 0, "g": ["Differences in AI adoption across students with different academic characteristics"], "gap": True},
        {"o": 4, "g": ["Academic achievement, academic self-concept, and motivation"]},
        {"o": 5, "g": ["Student identity, possible selves, and identity-based motivation"]},
        {"o": 6, "g": ["Self-authorship and intellectual independence in AI-supported learning"]},
        {"o": 7, "g": ["Epistemic agency in human–AI learning interactions"]},
        {"o": 8, "g": ["Learner autonomy, competence, motivation, and engagement in AI-supported education"], "span": 2, "also": [9]},
        {"o": 9},
    ]
}
GAP = {"education": ("As the literature matures, the more interesting question is how that ambivalence is distributed. "
       "Which students describe AI as empowering, which students describe it as risky, and which students attempt to hold both positions at once? "
       "Existing literature has often treated students as a broad category or differentiated them mainly by discipline, prior exposure, or general confidence. "
       "There is still relatively limited work examining whether students positioned differently within academic hierarchies, or at different stages of study, engage with AI in systematically different ways.")}


def fix(t):
    t = re.sub(r"/x([0-7][0-9a-f])", lambda m: chr(int(m.group(1), 16)), t)  # glyph codes some PDFs leave
    t = re.sub(r" ref:[A-Za-z0-9_-]+", "", t)
    t = re.sub(r"(\w) - (\w)", r"\1\2", t)
    t = re.sub(r"(\w)- (\w)", r"\1-\2", t)
    return re.sub(r"\( (\d{4})", r"(\1", t)


HEAD = re.compile(r"(\d+(\.\d+)*\.?\s+[A-Z].{0,70}|Introduction|Literature review|Background|Related work|Abstract|Keywords)$")


def blocks_pdf(lines, start_rx, end_rx):
    """PDF text: no blank lines between paragraphs; page markers, running heads and footers to drop."""
    start = next(i for i, l in enumerate(lines) if re.match(start_rx, l.strip()))
    end = next(i for i in range(start + 1, len(lines)) if re.match(end_rx, lines[i].strip()))
    shape = lambda s: re.sub(r"\d+", "N", s)
    freq = {}
    for l in lines:
        if l.strip() and not l.startswith("<!--"):
            freq[shape(l.strip())] = freq.get(shape(l.strip()), 0) + 1
    body = [l for l in lines[start:end] if l.strip()]
    widths = sorted(len(l.rstrip()) for l in body if not l.startswith("<!--"))
    full = widths[int(len(widths) * 0.6)] if widths else 78
    blocks, cur = [], []
    for l in lines[start:end]:
        s = l.strip()
        m = re.match(r"<!-- page (\d+) -->", s)
        if m:
            cur.append(f"\x01{m.group(1)}\x02"); continue
        if not s or re.match(r"Page \d+ of \d+", s) or (freq.get(shape(s), 0) >= 4 and len(s.split()) >= 3):
            continue
        if HEAD.match(s) and len(s) < 80 and not s.endswith((".", ",")):
            if cur: blocks.append(["p", " ".join(cur)]); cur = []
            blocks.append(["h", s]); continue
        cur.append(s)
        if (len(l.rstrip()) < full * 0.85 and re.search(r"[.?!:]\)?$", s)) or (s.startswith("RQ") and s.endswith("?")):
            blocks.append(["p", " ".join(cur)]); cur = []
    if cur: blocks.append(["p", " ".join(cur)])
    merged = []
    for b in blocks:
        b[1] = fix(re.sub(r"\s+", " ", b[1]).strip())
        if not b[1] or re.fullmatch(r"\x01\d+\x02", b[1]): continue
        if merged and b[0] == "p" and merged[-1][0] == "p" and merged[-1][1].startswith("RQ") and not merged[-1][1].endswith("?"):
            merged[-1][1] += " " + b[1]
        else:
            merged.append(b)
    return merged


def blocks_xml(lines):
    """XML text: '## Introduction', paragraphs separated by blank lines, up to the next '## '."""
    start = next(i for i, l in enumerate(lines) if re.match(r"##\s*Introduction", l))
    end = next(i for i in range(start + 1, len(lines)) if lines[i].startswith("## "))
    blocks, cur = [["h", "Introduction"]], []
    for l in lines[start + 1:end] + [""]:
        if l.strip():
            cur.append(l.strip())
        elif cur:
            blocks.append(["p", fix(" ".join(cur))]); cur = []
    return blocks


def clean(l):
    """Some maths PDFs give symbols as control characters; keep the known ones, drop the rest (\\x01 and \\x02 are our page marks)."""
    return re.sub(r"[\x00-\x08\x0b-\x1f]", lambda m: {"\x14": "≤", "\x15": "≥", "\x00": "−"}.get(m.group(0), ""), l)


def cut_lines(lines, cuts):
    """Leave out the article's own proofs: each cut runs from the first line matching `a` to the next line matching `b`."""
    for a, b in cuts:
        i = next(n for n, l in enumerate(lines) if re.match(a, l.strip()))
        j = next(n for n in range(i + 1, len(lines)) if re.match(b, lines[n].strip()))
        marks = [l for l in lines[i:j] if l.startswith("<!-- page")][-1:]
        lines = lines[:i] + ["[Proof left out.]"] + marks + lines[j:]
    return lines


def build(art):
    aid, d = art["id"], root / art["folder"]
    lines = [clean(l) for l in (d / "text.md").read_text(encoding="utf-8").split("\n")]
    lines = cut_lines(lines, art.get("cut", []))
    meta = json.loads((d / "meta.json").read_text(encoding="utf-8"))
    prompts = json.loads((d / "prompts.json").read_text(encoding="utf-8"))["prompts"]
    is_pdf = any(l.startswith("<!-- page") for l in lines)
    blocks = blocks_pdf(lines, art["start"], art["end"]) if is_pdf else blocks_xml(lines)

    # match on letters and digits only, so PDF quirks (ligatures, hyphen breaks, dash spacing) don't matter
    S, MAP = [], []
    for bi, (k, t) in enumerate(blocks):
        if k != "p": continue
        inmark = False
        for ci, ch in enumerate(t):
            if ch == "\x01": inmark = True; continue
            if ch == "\x02": inmark = False; continue
            if inmark: continue
            for c in unicodedata.normalize("NFKC", ch).lower():
                if c.isalnum():
                    S.append(c); MAP.append((bi, ci))
    S = "".join(S)
    norm = lambda t: "".join(c for c in unicodedata.normalize("NFKC", fix(t)).lower() if c.isalnum())
    marks, missed = {}, []

    def mark(text, tag):
        for sent in re.split(r"(?<=[.?!\]])\s+(?=[A-Z])", fix(re.sub(r"\s+", " ", clean(text)))):
            n = norm(sent)
            if len(n) < 12: continue
            i = S.find(n); L = len(n)
            if i < 0:
                i = S.find(n[:40]); L = len(n)
            if i < 0:
                missed.append((tag, sent[:60])); continue
            j_end = min(i + L, len(MAP)) - 1
            a, b = MAP[i], MAP[j_end]
            for bi in range(a[0], b[0] + 1):
                t = blocks[bi][1]
                lo = a[1] if bi == a[0] else 0
                hi = b[1] + 1 if bi == b[0] else len(t)
                for ci in range(lo, hi):
                    marks.setdefault((bi, ci), set()).add(tag)

    for p in prompts:
        mark(p["paragraph"], f"o{p['n']}")
    if aid in GAP:
        mark(GAP[aid], "gap")
    if missed:
        print(aid, "missed:", missed, file=sys.stderr)

    CIT = [re.compile(r"\((?:[^()]*?\b(?:19|20)\d{2}[a-z]?)+[^()]*\)"),
           re.compile(r"[A-Z][\w-]+(?: (?:and|&) [A-Z][\w-]+| et al\.)? \((?:19|20)\d{2}\)"),
           re.compile(r"\[\[?\d+\](?:\s*[–,-]\s*\[\d+\])*\]?")]

    def render(bi, t):
        cit = set()
        for rx in CIT:
            for m in rx.finditer(t):
                cit.update(range(m.start(), m.end()))
        outp, buf, key, inmark, pg = [], [], None, False, ""

        def flush():
            if not buf: return
            tags, c = key
            txt = html.escape("".join(buf)); cls = " cite" if c else ""
            if tags:
                outp.append(f'<span class="hl{cls}" data-t="{" ".join(sorted(tags))}">{txt}</span>')
            elif c:
                outp.append(f'<span class="cite">{txt}</span>')
            else:
                outp.append(txt)
            buf.clear()
        for ci, ch in enumerate(t):
            if ch == "\x01": flush(); inmark = True; pg = ""; continue
            if ch == "\x02":
                inmark = False; outp.append(f'<span class="pg">p.&#8239;{pg}</span>'); continue
            if inmark: pg += ch; continue
            k = (frozenset(marks.get((bi, ci), ())), ci in cit)
            if k != key: flush(); key = k
            buf.append(ch)
        flush()
        return "".join(outp)

    RQ = ' class="rq"'
    body = "\n".join(f"<h3>{html.escape(t)}</h3>" if k == "h" else
                     f"<p{RQ if t.startswith('RQ') else ''}>{render(bi, t)}</p>"
                     for bi, (k, t) in enumerate(blocks))
    topics = [{"n": p["n"], "topic": p["topic"], "type": p["type"], "page": p.get("page") or "",
               "cited": len(p["ground_truth"]), "oa": sum(1 for g in p["ground_truth"] if g.get("is_oa")),
               "refs": [{"label": g["label"], "title": g.get("title") or "", "oa": g.get("oa_status") or ""} for g in p["ground_truth"]]}
              for p in prompts]
    first_author = (meta.get("authors") or [""])[0].split(",")[0].split()[-1] if meta.get("authors") else ""
    by = art.get("by") or f"{first_author} et al."
    src = (f"{html.escape(by)} ({meta.get('publication_date', '')[:4]}), {html.escape(meta.get('journal') or '')}. "
           f'<a href="https://doi.org/{html.escape(meta["doi"])}">doi.org/{html.escape(meta["doi"])}</a>. '
           f"{art['shown']} only; text from the {'PDF' if is_pdf else 'Europe PMC XML'}.{art.get('note', '')}")
    oa_total = sum(t["oa"] for t in topics); c_total = sum(t["cited"] for t in topics)
    return {"id": aid, "title": meta["title"], "src": src, "body": body, "topics": topics,
            "rows": GPT_ROWS.get(aid), "summary": f"{len(topics)} topics, {c_total} cited papers, {oa_total} open access"}


arts = [dict(build(a), tab=a["tab"]) for a in ARTICLES if (root / a["folder"] / "prompts.json").exists()]
tabs = "".join(f'<a class="tab" href="#{a["id"]}" data-art="{a["id"]}">{html.escape(a["tab"])}</a>' for a in arts)
panels = []
for a in arts:
    gpt = bool(a["rows"])
    head = ('<th>#</th><th>Ours (skill)</th><th>GPT (mentor)</th><th class="r">Cited (OA)</th>' if gpt
            else '<th>#</th><th>Topic</th><th>Type</th><th class="r">Cited (OA)</th>')
    intro = ("Pilot article: our topics next to the list ChatGPT gave the mentor." if gpt
             else "Our topics from the current skill version.")
    panels.append(f'''<section class="wrap" id="p-{a["id"]}" data-art="{a["id"]}" hidden>
<aside class="side"><div>
<p class="intro">{intro} {html.escape(a["summary"])}.</p>
<div class="scroll"><table class="tbl"><thead><tr>{head}</tr></thead><tbody></tbody></table></div>
<div class="detail" aria-live="polite"><h4>Click a topic</h4><span class="none">Its sentences light up in the article, and the papers it cites are listed here.</span></div>
<div class="key"><span><span class="sw" style="background:var(--hl)"></span>sentences the topic is based on</span>{'<span><span class="sw" style="background:var(--gap)"></span>research gap (no citations)</span>' if gpt else ''}</div>
</div></aside>
<main class="art"><h2>{html.escape(a["title"])}</h2><p class="src">{a["src"]}</p>
{a["body"]}
</main></section>''')

data = {a["id"]: {"topics": a["topics"], "rows": a["rows"]} for a in arts}
page = tpl.read_text(encoding="utf-8")
page = page.replace("<!--TABS-->", tabs).replace("<!--PANELS-->", "\n".join(panels))
page = page.replace("/*DATA*/{}", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
out.write_text(page, encoding="utf-8")
print("wrote", out, [(a["id"], a["summary"]) for a in arts])
