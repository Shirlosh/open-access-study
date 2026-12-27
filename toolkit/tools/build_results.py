"""Turn the saved answers of the AI tools into one Excel file.

Usage (from the project root): python toolkit/tools/build_results.py [--answers data/answers] [--out data/results/results.xlsx]

Reads data/answers/<tool>/<field>/<key>/p<n>.json (format: data/answers/README.md), looks every returned article up in
OpenAlex and writes the tabs Questions, Articles and Every answer. Answer files are never changed. Lookups are kept in
metadata.json next to the Excel file, so a second run only looks up new articles (delete it to refresh citation counts).
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/extract-review-prompts/scripts"))
from finalize_prompts import content, letters, load_env, norm_doi  # noqa: E402

FIELDS = "id,doi,title,publication_year,type,is_retracted,open_access,authorships,primary_location,cited_by_count,referenced_works_count"
DOI = re.compile(r"10\.\d{4,9}/[^\s\"<>?#]+", re.I)


def doi_of(p):
    for v in (p.get("doi"), p.get("url")):
        m = DOI.search(urllib.parse.unquote(v or ""))
        if m:
            d = norm_doi(m.group(0)).rstrip(").,;/")
            return re.sub(r"/(full|abstract|pdf|epdf|html)$", "", d)
    m = re.search(r"arxiv\.org/(?:abs|pdf)/(\d{4}\.\d{4,5})", p.get("url") or "", re.I)
    return f"10.48550/arxiv.{m.group(1)}" if m else ""


def same_title(a, b):
    """Same title, allowing a missing subtitle or small wording differences."""
    la, lb = letters(a), letters(b)
    if not la or not lb:
        return False
    if la == lb or (min(len(la), len(lb)) >= 25 and (la.startswith(lb) or lb.startswith(la))):
        return True
    ca, cb = content(a), content(b)
    return len(ca | cb) >= 4 and len(ca & cb) / len(ca | cb) >= 0.8


def openalex(params):
    """Results list, or None when OpenAlex did not answer."""
    params = {**params, "select": FIELDS}
    if os.environ.get("OPENALEX_API_KEY"):
        params["api_key"] = os.environ["OPENALEX_API_KEY"]
    req = urllib.request.Request("https://api.openalex.org/works?" + urllib.parse.urlencode(params),
                                 headers={"User-Agent": "ai-open-access-study/0.1"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.loads(r.read().decode("utf-8")).get("results", [])
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500:
                return None
        except (OSError, ValueError):
            pass
        time.sleep(2 * (attempt + 1))
    return None


def record(w, how):
    src = (w.get("primary_location") or {}).get("source") or {}
    oa = w.get("open_access") or {}
    names = [(a.get("author") or {}).get("display_name") or "" for a in w.get("authorships") or []]
    return {"found": how, "id": w.get("id"), "doi": norm_doi(w.get("doi")), "title": w.get("title"), "year": w.get("publication_year"),
            "type": w.get("type"), "retracted": bool(w.get("is_retracted")), "is_oa": oa.get("is_oa"), "oa_status": oa.get("oa_status"),
            "n_authors": len(names), "authors": "; ".join(names), "journal": src.get("display_name"),
            "publisher": src.get("host_organization_name"), "cites": w.get("referenced_works_count"),
            "cited_by": w.get("cited_by_count"), "looked_up": date.today().isoformat()}


def by_title(p):
    q = re.sub("[\u2018\u2019\u02bc]", "'", p.get("title") or "")  # keep apostrophes: "Women s" finds nothing
    q = " ".join(re.sub(r"[^\w\s'-]", " ", q).split())
    if len(letters(q)) < 10:
        return {"found": "not found"}
    year = int(p["year"]) if str(p.get("year") or "").isdigit() else None
    hits = []
    for params in ({"filter": "title.search:" + q}, {"search": q}):  # the second search forgives a wrong word
        res = openalex({**params, "per_page": 10})
        if res is None:
            return {"found": "lookup failed"}
        hits = [w for w in res if same_title(p["title"], w.get("title"))]
        if hits:
            break
    near = [w for w in hits if not year or not w.get("publication_year") or abs(w["publication_year"] - year) <= 1]
    if near:
        return record(max(near, key=lambda w: w.get("cited_by_count") or 0), "by title")
    if hits:
        return record(max(hits, key=lambda w: w.get("cited_by_count") or 0), "by title, other year: check")
    return {"found": "not found"}


def look_up(items, cache):
    """items: {key: paper as the tool wrote it}. Fills cache[key]."""
    todo = {k: p for k, p in items.items() if cache.get(k, {}).get("found") in (None, "lookup failed")}
    dois = sorted({doi_of(p) for p in todo.values() if doi_of(p) and "|" not in doi_of(p) and "," not in doi_of(p)})
    batches = [dois[i:i + 50] for i in range(0, len(dois), 50)]
    works, failed = {}, set()
    with ThreadPoolExecutor(4) as ex:
        for b, res in zip(batches, ex.map(lambda b: openalex({"filter": "doi:" + "|".join(b), "per_page": 100}), batches)):
            if res is None:
                failed.update(b)
            for w in res or []:
                works[norm_doi(w.get("doi"))] = w

        def one(kp):
            k, p = kp
            d = doi_of(p)
            w = works.get(d)
            if w and (not p.get("title") or same_title(p["title"], w.get("title"))):
                return k, record(w, "by DOI")
            if d in failed:
                return k, {"found": "lookup failed"}
            r = by_title(p)
            if w and r["found"] == "not found":  # the DOI exists, but it is another article
                r = {"found": "not found", "note": f"the DOI the tool gave belongs to: {w.get('title')}"}
            elif d and r.get("doi") and r["doi"] != d:
                r["note"] = f"the tool gave another DOI: {d}"
            return k, r
        for k, r in ex.map(one, todo.items()):
            cache[k] = r


def sheet(wb, title, head, rows, widths, wrap=True):
    ws = wb.create_sheet(title)
    ws.append(head)
    for r in rows:
        ws.append([ILLEGAL_CHARACTERS_RE.sub("", v)[:32000] if isinstance(v, str) else v for v in r])
    for row in ws.iter_rows():
        for c in row:
            if isinstance(c.value, str) and c.value.startswith("="):
                c.data_type = "s"  # text from a tool is never a formula
            c.alignment = Alignment(wrap_text=wrap, vertical="top")
    for c in ws[1]:
        c.font, c.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="1F3864")
    for i in range(len(head)):
        ws.column_dimensions[get_column_letter(i + 1)].width = widths[min(i, len(widths) - 1)]
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--answers", default="data/answers")
    ap.add_argument("--articles", default="data/articles")
    ap.add_argument("--out", default="data/results/results.xlsx")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    load_env()
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    answers, bad = [], []
    for f in sorted(Path(a.answers).glob("*/*/*/p*.json")):
        try:
            j = json.loads(f.read_text(encoding="utf-8-sig"))
            tool, field, key = f.parts[-4:-1]
            answers.append({"tool": tool, "field": field, "key": key, "n": int(f.stem[1:]), "j": j, "papers": j.get("papers") or []})
        except (ValueError, AttributeError) as e:
            bad.append(f"{f}: {e}")
    if not answers:
        sys.exit("no answers found in " + a.answers)

    prompts = {}  # (field, key) -> prompts.json
    for x in answers:
        p = Path(a.articles) / x["field"] / x["key"] / "prompts.json"
        if (x["field"], x["key"]) not in prompts:
            prompts[x["field"], x["key"]] = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}

    items = {}
    for x in answers:
        for p in x["papers"]:
            p["_k"] = f"{doi_of(p)}|{letters(p.get('title'))}"
            items.setdefault(p["_k"], p)
    store = out.parent / "metadata.json"
    cache = json.loads(store.read_text(encoding="utf-8")) if store.exists() else {}
    look_up(items, cache)
    store.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")

    tools = sorted({x["tool"] for x in answers})
    questions, articles, flat = {}, {}, []
    for x in answers:
        src = prompts[x["field"], x["key"]]
        pr = next((p for p in src.get("prompts", []) if p["n"] == x["n"]), {})
        truth = {g["doi"].lower() for g in pr.get("ground_truth", [])}
        truth_titles = [g["title"] for g in pr.get("ground_truth", []) if g.get("title")]
        q = questions.setdefault((x["field"], x["key"], x["n"]), {
            "topic": pr.get("topic") or x["j"].get("question", ""), "type": pr.get("type", ""),
            "source": (src.get("article") or {}).get("title", x["key"]), "cited": len(truth), "cells": {}})
        lines = []
        for i, p in enumerate(x["papers"], 1):
            m = cache[p["_k"]]
            doi = m.get("doi") or ""
            title = m.get("title") or p.get("title")  # titles too: the same paper can have a preprint and a journal DOI
            in_truth = (bool(doi) and doi in truth) or any(same_title(title, t) for t in truth_titles)
            aid = m.get("id") or "t:" + letters(p.get("title"))
            r = articles.setdefault(aid, {"m": m, "p": p, "tools": set(), "times": 0, "truth": False, "notes": set()})
            r["tools"].add(x["tool"]); r["times"] += 1; r["truth"] |= in_truth
            if m.get("note"):
                r["notes"].add(m["note"])
            lines.append(f"{p.get('rank') or i}. {p.get('title') or '(no title)'}" + (f" ({p['year']})" if p.get("year") else ""))
            flat.append([x["tool"], x["field"], f"{x['key']}-p{x['n']}", q["topic"], p.get("rank") or i, m.get("title") or p.get("title"),
                         pay(m), doi, "yes" if in_truth else "no", m["found"]])
        q["cells"][x["tool"]] = "\n".join(lines) or f"({x['j'].get('status') or 'no papers'})"

    wb = Workbook()
    wb.remove(wb.active)
    sheet(wb, "Questions", ["Field", "Question (topic)", "Type", "Source article", "Papers its authors cited", "Question ID", *tools],
          [[f, q["topic"], q["type"], q["source"], q["cited"], f"{k}-p{n}", *[q["cells"].get(t, "") for t in tools]]
           for (f, k, n), q in sorted(questions.items())], [16, 40, 13, 40, 14, 30, 60])
    sheet(wb, "Articles", ["Title", "Year", "Payment", "OA type", "Number of authors", "Authors", "Journal", "Publisher", "Kind",
                           "Papers it cites", "Cited by others", "DOI", "Returned by", "Times returned",
                           "Cited by the source article for that topic", "Retracted", "Found in OpenAlex", "Notes"],
          [[m.get("title") or p.get("title"), m.get("year") or p.get("year"), pay(m), m.get("oa_status"), m.get("n_authors"),
            m.get("authors") or p.get("authors"), m.get("journal") or p.get("journal"), m.get("publisher"), m.get("type"), m.get("cites"),
            m.get("cited_by"), m.get("doi") or doi_of(p), ", ".join(sorted(r["tools"])), r["times"], "yes" if r["truth"] else "no",
            "yes" if m.get("retracted") else "", m["found"], "; ".join(sorted(r["notes"]))]
           for r in sorted(articles.values(), key=lambda r: -r["times"]) for m, p in [(r["m"], r["p"])]],
          [55, 8, 13, 11, 11, 45, 32, 24, 12, 10, 11, 30, 28, 10, 16, 10, 18, 40])
    sheet(wb, "Every answer", ["Tool", "Field", "Question ID", "Question (topic)", "Rank", "Article", "Payment", "DOI",
                               "Cited by the source article for that topic", "Found in OpenAlex"], flat, [18, 16, 32, 45, 7, 60, 13, 30, 16, 18])
    wb.save(out)

    found = [r["m"]["found"] for r in articles.values()]
    print(f"SAVED {out}: {len(questions)} questions, {len(tools)} tools, {len(articles)} different articles "
          f"({found.count('not found')} not found, {found.count('lookup failed')} lookups failed: run again)")
    for b in bad:
        print("UNREADABLE", b)


def pay(m):
    return {True: "open access", False: "paywalled"}.get(m.get("is_oa"), "unknown")


if __name__ == "__main__":
    main()
