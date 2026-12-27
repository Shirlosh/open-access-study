"""Get one article's full text and reference list, ready for prompt extraction.

Usage:
  python prepare_article.py <doi> [<doi> ...] [--selected data/articles/selected/selected.xlsx]
                            [--articles-dir data/articles] [--force]

For each DOI (must be in selected.xlsx, which gives field and journal) it writes
<articles-dir>/<field>/<key>/ with:
  source.xml | source.pdf | source.html   the downloaded full text (first source that works)
  text.md                                 plain text with section headings; citations kept as written;
                                          from XML, citations are shown as [ref:ID] and the reference
                                          list at the end has the same IDs
  meta.json                               article details, how the text was obtained, and the
                                          reference list from Crossref and OpenAlex (DOI, title, year,
                                          authors, OA status) used later to resolve citations
If no full text can be downloaded, meta.json says so ("fulltext": "missing"): put the PDF by hand
in the folder as source.pdf and run again.

Full-text sources tried, in order:
  1. a file saved by hand in the folder
  2. the routes in fetch_fulltext.py (Europe PMC, OpenAlex cached PDF, publisher APIs, OA links)
  3. the publisher's web page (HTML)

--all prepares every article in selected.xlsx (skipping ones already done) and writes
<articles-dir>/manual/manual-downloads.csv with the articles still missing full text.
"""
import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

import urllib.error
import urllib.parse
import urllib.request

from lxml import etree, html as lhtml
from openpyxl import load_workbook

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch_fulltext  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")

UA = {"User-Agent": "Mozilla/5.0 (research script; ai-open-access-study)"}
OPENALEX = "https://api.openalex.org"


def load_env():
    for folder in [Path.cwd(), *Path(__file__).resolve().parents]:
        env = folder / ".env"
        if env.is_file():
            for line in env.read_text(encoding="utf-8-sig").splitlines():
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    v = v.strip().strip('"').strip("'")
                    if v and not os.environ.get(k.strip()):
                        os.environ[k.strip()] = v
            return


def article_key(doi):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", doi.replace("https://doi.org/", "")).strip("_")


class Resp:
    """Small response object (urllib uses the Windows certificate store, which works on this network)."""
    def __init__(self, status, content, headers, url):
        self.status_code, self.content, self.headers, self.url = status, content, headers, url
        self.ok = 200 <= status < 300

    def json(self):
        return json.loads(self.content.decode("utf-8"))


def get(url, params=None):
    if params:
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    for i in range(3):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                return Resp(r.status, r.read(), {k.lower(): v for k, v in r.headers.items()}, r.geturl())
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and i < 2:
                time.sleep(3 * (i + 1))
                continue
            return Resp(e.code, b"", {}, url)
        except (urllib.error.URLError, OSError):  # OSError covers socket.timeout on Python 3.9
            if i == 2:
                return None
            time.sleep(3)


def oa(path, **params):
    key = os.environ.get("OPENALEX_API_KEY")
    if key:
        params["api_key"] = key
    r = get(f"{OPENALEX}/{path}", params=params)
    return r.json() if r is not None and r.ok else None


# ---------- full text ----------

def try_europepmc(pmcid):
    if not pmcid:
        return None
    pmc = "PMC" + pmcid.rstrip("/").rsplit("/", 1)[-1].replace("PMC", "")
    r = get(f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmc}/fullTextXML")
    if r is not None and r.ok and b"<article" in r.content[:5000] and b"<body" in r.content:
        return "xml", r.content, f"Europe PMC {pmc}"
    return None


def try_pdf(urls):
    for u in urls:
        r = get(u)
        if r is not None and r.ok and r.content[:5] == b"%PDF-":
            return "pdf", r.content, u
    return None


def try_html(url):
    r = get(url)
    if r is not None and r.ok and "html" in r.headers.get("content-type", ""):
        try:
            doc = lhtml.fromstring(r.content)
        except Exception:  # empty or broken page
            return None
        text = " ".join(doc.xpath("//p//text()"))
        if len(text.split()) > 1500:  # a real article page, not a cookie wall or abstract-only page
            return "html", r.content, r.url
    return None


# ---------- text extraction ----------

def jats_to_md(xml):
    root = etree.fromstring(xml, parser=etree.XMLParser(recover=True, resolve_entities=False, no_network=True))
    out = []
    title = root.findtext(".//article-meta//article-title") or ""
    out.append(f"# {' '.join(title.split())}\n")

    def inline(el):
        parts = [el.text or ""]
        for ch in el:
            tag = etree.QName(ch).localname if isinstance(ch.tag, str) else ""
            if tag == "xref" and ch.get("ref-type") == "bibr":
                rids = ch.get("rid", "").split()
                label = "".join(ch.itertext()).strip()
                parts.append(f"[{label} ref:{','.join(rids)}]")
            elif tag in ("table-wrap", "fig", "disp-formula"):
                pass
            else:
                parts.append(inline(ch))
            parts.append(ch.tail or "")
        return "".join(parts)

    def walk(sec, level):
        t = sec.find("title")
        if t is not None:
            out.append(f"\n{'#' * min(level, 6)} {' '.join(''.join(t.itertext()).split())}\n")
        for ch in sec:
            tag = etree.QName(ch).localname if isinstance(ch.tag, str) else ""
            if tag == "p":
                out.append(" ".join(inline(ch).split()) + "\n")
            elif tag == "sec":
                walk(ch, level + 1)

    body = root.find(".//body")
    if body is not None:
        walk(body, 1)
    refs = []
    for ref in root.iter("ref"):
        rid = ref.get("id")
        txt = " ".join(" ".join(ref.itertext()).split())
        doi = next((p.text for p in ref.iter("pub-id") if p.get("pub-id-type") == "doi" and p.text), "")
        refs.append({"id": rid, "text": txt, "doi": doi.strip().lower()})
    out.append("\n## References\n")
    for r in refs:
        out.append(f"[ref:{r['id']}] {r['text']}\n")
    return "\n".join(out), refs


def elsevier_to_md(xml):
    """Elsevier full-text XML (Article Retrieval API) -> same markdown and refs as jats_to_md."""
    root = etree.fromstring(xml, parser=etree.XMLParser(recover=True, resolve_entities=False, no_network=True))
    ln = lambda el: etree.QName(el).localname if isinstance(el.tag, str) else ""
    first = lambda name: next((e for e in root.iter() if ln(e) == name), None)
    out = []
    t = first("title")
    out.append(f"# {' '.join(''.join(t.itertext()).split()) if t is not None else ''}\n")
    labels = {}
    for b in root.iter():
        if ln(b) == "bib-reference":
            lab = next((e for e in b if ln(e) == "label"), None)
            labels[b.get("id")] = "".join(lab.itertext()).strip() if lab is not None else ""

    def inline(el):
        parts = [el.text or ""]
        for ch in el:
            tag = ln(ch)
            if tag in ("cross-ref", "cross-refs") and any(r in labels for r in ch.get("refid", "").split()):
                parts.append(f"[{''.join(ch.itertext()).strip()} ref:{','.join(ch.get('refid', '').split())}]")
            elif tag in ("float-anchor", "display", "formula", "table", "figure"):
                pass
            else:
                parts.append(inline(ch))
            parts.append(ch.tail or "")
        return "".join(parts)

    def walk(sec, level):
        for ch in sec:
            tag = ln(ch)
            if tag == "section-title":
                out.append(f"\n{'#' * min(level, 6)} {' '.join(''.join(ch.itertext()).split())}\n")
            elif tag == "para":
                out.append(" ".join(inline(ch).split()) + "\n")
            elif tag == "section":
                walk(ch, level + 1)

    secs = first("sections")
    if secs is not None:
        walk(secs, 1)
    refs = []
    for b in root.iter():
        if ln(b) != "bib-reference":
            continue
        doi = next(("".join(e.itertext()).strip().lower() for e in b.iter() if ln(e) == "doi"), "")
        refs.append({"id": b.get("id"), "text": " ".join(" ".join(b.itertext()).split()), "doi": doi})
    out.append("\n## References\n")
    for r in refs:
        out.append(f"[ref:{r['id']}] {r['text']}\n")
    return "\n".join(out), refs


def pdf_to_md(data, path):
    from pypdf import PdfReader
    reader = PdfReader(str(path))
    pages = []
    for p in reader.pages:
        try:
            pages.append(p.extract_text() or "")
        except Exception:  # pypdf gives up on some pages (odd fonts, huge content streams)
            pages.append(None)
    if None in pages:  # second reader for the pages pypdf could not read
        try:
            from pdfminer.high_level import extract_text
            for i, t in enumerate(pages):
                if t is None:
                    pages[i] = extract_text(str(path), page_numbers=[i]) or ""
        except Exception:
            pass
        pages = [t if t is not None else "[page text could not be extracted]" for t in pages]
    return "\n\n".join(f"<!-- page {i + 1} -->\n{t}" for i, t in enumerate(pages))


def html_to_md(data):
    doc = lhtml.fromstring(data)
    for bad in doc.xpath("//script|//style|//nav|//header|//footer|//aside"):
        bad.drop_tree()
    main = (doc.xpath("//article") or doc.xpath("//main") or [doc.body])[0]
    out = []
    for el in main.iter("h1", "h2", "h3", "h4", "p", "li"):
        t = " ".join(el.text_content().split())
        if not t:
            continue
        out.append(f"\n{'#' * int(el.tag[1])} {t}\n" if el.tag.startswith("h") else t)
    return "\n".join(out)


# ---------- references ----------

def crossref_refs(doi):
    r = get("https://api.crossref.org/works/" + urllib.parse.quote(doi, safe="/"))
    if r is None or not r.ok:
        return []
    out = []
    for i, ref in enumerate(r.json()["message"].get("reference", []), 1):
        out.append({"n": i, "key": ref.get("key", ""), "doi": (ref.get("DOI") or "").lower(),
                    "author": ref.get("author", ""), "year": ref.get("year", ""),
                    "title": ref.get("article-title") or ref.get("volume-title") or "",
                    "unstructured": ref.get("unstructured", "")})
    return out


def openalex_refs(work_ids):
    out = []
    ids = [w.rsplit("/", 1)[-1] for w in work_ids]
    for i in range(0, len(ids), 50):
        d = oa("works", filter="openalex_id:" + "|".join(ids[i:i + 50]), per_page=50,
               select="id,doi,title,publication_year,open_access,authorships")
        for w in (d or {}).get("results", []):
            out.append({"openalex_id": w["id"], "doi": (w.get("doi") or "").replace("https://doi.org/", "").lower(),
                        "title": w.get("title") or "", "year": w.get("publication_year"),
                        "oa_status": (w.get("open_access") or {}).get("oa_status"),
                        "is_oa": (w.get("open_access") or {}).get("is_oa"),
                        "authors": [((a.get("author") or {}).get("display_name") or "") for a in (w.get("authorships") or [])][:10]})
    return out


# ---------- main ----------

CUTOFF = "2026-08-01"  # same as collect-articles


def preprint_stamp(text):
    """(date, id) if the text itself is a preprint, from the stamp preprint servers print on the pages; else None."""
    m = re.search(r"arXiv:\s?(\d{2})(\d{2})\.\d{4,5}v\d+", text[:5000])
    if m:
        return f"20{m.group(1)}-{m.group(2)}-01", m.group(0)
    if len(re.findall(r"(?:bio|med)Rxiv (?:preprint|a license)", text)) >= 3:  # printed on every page
        ids = re.findall(r"10\.(?:1101|64898)/(20\d\d)\.(\d\d)\.(\d\d)\.\d+", text)
        if ids:
            top = max(set(ids), key=ids.count)
            return "-".join(top), "bioRxiv/medRxiv preprint"
    return None


def read_selected(path):
    rows = list(load_workbook(path, read_only=True).active.iter_rows(values_only=True))
    h = list(rows[0])
    return {str(r[h.index("doi")]).replace("https://doi.org/", "").lower(): dict(zip(h, r)) for r in rows[1:] if r[h.index("doi")]}


def prepare(doi, sel, articles_dir, force):
    doi = doi.replace("https://doi.org/", "").lower()
    row = sel.get(doi)
    if not row:
        print(f"!! {doi}: not in selected.xlsx")
        return None
    folder = Path(articles_dir) / row["field"] / article_key(doi)
    folder.mkdir(parents=True, exist_ok=True)
    meta_path = folder / "meta.json"
    old = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    if old and not force and old.get("fulltext") != "missing":
        if not old.get("references_openalex"):  # may have been lost to a timeout or API limit: try once more
            w = oa(f"works/{row['openalex_id'].rsplit('/', 1)[-1]}", select="referenced_works") or {}
            refs = openalex_refs(w.get("referenced_works") or [])
            if refs:
                old["references_openalex"] = refs
                old["references_crossref"] = old.get("references_crossref") or crossref_refs(doi)
                meta_path.write_text(json.dumps(old, indent=1, ensure_ascii=False), encoding="utf-8")
                print(f"== {doi}: already prepared; reference list added ({len(refs)})")
                return folder
        print(f"== {doi}: already prepared")
        return folder

    w = oa(f"works/{row['openalex_id'].rsplit('/', 1)[-1]}",
           select="id,doi,title,publication_date,ids,authorships,open_access,best_oa_location,locations,referenced_works,primary_location,has_content") or {}
    meta = {"doi": doi, "key": article_key(doi), "field": row["field"], "journal": row["journal"],
            "title": w.get("title") or row.get("title"), "publication_date": w.get("publication_date"),
            "authors": [((a.get("author") or {}).get("display_name") or "") for a in (w.get("authorships") or [])],
            "openalex_id": row["openalex_id"]}

    # full text: a hand-placed file wins, then the publisher routes in fetch_fulltext.py, then the web page
    got = None
    pdfs = [f for f in folder.glob("*.pdf") if f.name != "source.pdf"]
    if not (folder / "source.pdf").exists() and len(pdfs) == 1:
        pdfs[0].rename(folder / "source.pdf")  # a PDF saved by hand under its download name
    for ext in ("xml", "elsevier", "pdf", "html"):
        if (folder / f"source.{ext}").exists():
            got = (ext, (folder / f"source.{ext}").read_bytes(), "file saved by hand")
            break
    tried = []
    if not got:
        res, publisher, tried = fetch_fulltext.fetch(doi, w)
        meta["publisher"] = publisher
        if res:
            got = res
    if not got:
        got = try_html("https://doi.org/" + doi)
        if got is None:
            tried.append(("article web page", "no full text (blocked or abstract only)"))

    jats_refs = []
    if got:
        kind, data, src = got
        if kind == "jats":
            kind = "xml"
        (folder / f"source.{kind}").write_bytes(data)
        if kind == "xml":
            text, jats_refs = jats_to_md(data)
        elif kind == "elsevier":
            text, jats_refs = elsevier_to_md(data)
        elif kind == "pdf":
            text = pdf_to_md(data, folder / "source.pdf")
        else:
            text = html_to_md(data)
        (folder / "text.md").write_text(text, encoding="utf-8", errors="replace")
        meta.update(fulltext=kind, fulltext_source=src, words=len(text.split()))
        stamp = preprint_stamp(text)
        if stamp:
            meta["text_is_preprint"] = f"{stamp[1]} ({stamp[0]})"
            if stamp[0] < CUTOFF:
                print(f"!! {doi}: the text is a preprint from {stamp[0]} ({stamp[1]}), before the cutoff: drop this article")
    else:
        meta.update(fulltext="missing", fulltext_source="",
                    note="No route worked (see fulltext_tried). Add the publisher's key to .env, or save the PDF here as source.pdf, and run again.")
    meta["fulltext_tried"] = [f"{n}: {why}" for n, why in tried]

    meta["references_jats"] = jats_refs
    meta["references_crossref"] = crossref_refs(doi)
    meta["references_openalex"] = openalex_refs(w.get("referenced_works") or [])
    meta_path.write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{'OK' if got else '!!'} {row['field']:16} {doi:40} text: {meta['fulltext']:7} "
          f"words: {meta.get('words', 0):6} refs crossref/openalex/jats: "
          f"{len(meta['references_crossref'])}/{len(meta['references_openalex'])}/{len(jats_refs)}"
          + (f"  via {meta.get('fulltext_source')}" if got else ""))
    if not got:
        for line in meta["fulltext_tried"]:
            print(f"     - {line}")
    return folder


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dois", nargs="*")
    ap.add_argument("--all", action="store_true", help="every article in selected.xlsx; writes manual-downloads.csv")
    ap.add_argument("--selected", default="data/articles/selected/selected.xlsx")
    ap.add_argument("--articles-dir", default="data/articles")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    load_env()
    sel = read_selected(a.selected)
    dois = list(sel) if a.all else a.dois
    for i, d in enumerate(dois, 1):
        if a.all:
            print(f"[{i}/{len(dois)}] ", end="")
        try:
            prepare(d, sel, a.articles_dir, a.force)
        except Exception as e:  # one bad article must not stop a long run
            print(f"!! {d}: error {e!r}")
    if a.all:
        write_manual_list(sel, a.articles_dir)


def write_manual_list(sel, articles_dir):
    """List the articles still without full text, with a link to download each by hand."""
    import csv
    missing = []
    for doi, row in sel.items():
        folder = Path(articles_dir) / row["field"] / article_key(doi)
        m = folder / "meta.json"
        meta = json.loads(m.read_text(encoding="utf-8")) if m.exists() else {"fulltext": "missing"}
        if meta.get("fulltext") == "missing":
            missing.append([row["field"], row["journal"], meta.get("publisher", ""), doi, "https://doi.org/" + doi,
                            str(folder), " | ".join(meta.get("fulltext_tried") or []), ""])
    out = Path(articles_dir) / "manual" / "manual-downloads.csv"
    out.parent.mkdir(exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["field", "journal", "publisher", "doi", "link", "save PDF into this folder", "routes tried", "done"])
        w.writerows(sorted(missing))
    print(f"\n{len(sel) - len(missing)} of {len(sel)} have full text; {len(missing)} to download by hand -> {out}")


if __name__ == "__main__":
    main()
