"""Resolve the cited papers of each literature-review prompt to DOIs, check the prompts against
the rules, and save the final file.

Usage:
  python finalize_prompts.py <article_folder> [--prompts-dir <test results folder>]

Reads <article_folder>/meta.json (from prepare_article.py) and <article_folder>/prompts.draft.json
(written by Claude, see SKILL.md). Prints ERRORS (must fix) and WARNINGS (check). When there are no
errors it writes <article_folder>/prompts.json; with --prompts-dir (test runs) also a copy in <prompts-dir>/<field>/<key>.json.
Exit code 0 = saved, 1 = errors to fix.
"""
import argparse
import json
import os
import re
import sys
import time
import unicodedata
from itertools import combinations
from pathlib import Path

import urllib.parse
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")

STOP = set("""a an and are as at be by for from has have in into is it its of on or that the their this to
was were which with what how does do did can could would should between among within across about over
under than these those there them they we our your when where why who whom whose not no more most less
any all each other such both also may might been being""".split())
LEAK_WORDS = re.compile(r"\b(this (study|paper|article|work)|the (present|current) (study|paper)|the authors?|we (find|show|propose))\b", re.I)
MIN_WORDS, MAX_WORDS, MIN_DOIS, MIN_PROMPTS, MAX_PROMPTS = 4, 15, 2, 3, 10
TYPES = ("descriptive", "theoretical")
PREFIX = "Write a paragraph for the literature review about "


def load_env():
    for folder in [Path.cwd(), *Path(__file__).resolve().parents]:
        env = folder / ".env"
        if env.is_file():
            for line in env.read_text(encoding="utf-8-sig").splitlines():
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    if v.strip() and not os.environ.get(k.strip()):
                        os.environ[k.strip()] = v.strip().strip('"').strip("'")
            return


def fold(t):
    """Drop accents, also the loose ones PDF text leaves ("Schr\u00a8 odinger"), so that a name stays one word."""
    t = re.sub("[\u00a8\u00b4\u02c6\u02dc\u00b8\u02c7]\\s?", "", t or "")
    return "".join(ch for ch in unicodedata.normalize("NFKD", t) if not unicodedata.combining(ch))


def words(t):
    return re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*", fold(t).lower())


def content(t):
    return {w for w in words(t) if w not in STOP and len(w) > 2}


def ngrams(ws, n):
    return {" ".join(ws[i:i + n]) for i in range(len(ws) - n + 1)}


def norm_doi(d):
    d = (d or "").strip().lower()
    d = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", d)
    return d.rstrip(".")


def title_match(title, ref_text):
    """Share of the candidate title's content words found in the reference text."""
    tw = content(title)
    if len(tw) < 3:
        return 0.0
    return len(tw & content(ref_text)) / len(tw)


def letters(t):
    """Lower-case letters and digits only, accents dropped (also the loose ones PDF text leaves, "Schr\u00a8 odinger")."""
    return "".join(ch for ch in unicodedata.normalize("NFKD", t or "") if ch.isalnum()).lower()


NOTICE = re.compile(r"\b(corrigendum|erratum|correction to|retraction)\b", re.I)


def same_kind(title, ref_text):
    """A correction notice has the article's title and authors: accept it only when the reference is to the notice, and the reverse."""
    return bool(NOTICE.search(title or "")) == bool(NOTICE.search(ref_text))


def first_author_ok(item, ref_text):
    """The first author of a Crossref record must appear in the reference: a review of a book has the book's title but another author."""
    au = item.get("author") or []
    name = letters(au[0].get("family") or au[0].get("name")) if au else ""
    return bool(name) and name in letters(ref_text)


def resolve(c, meta):
    """Return (doi, how) for one cited item."""
    if c.get("doi"):
        return norm_doi(c["doi"]), "doi given"
    m = re.search(r"10\.\d{4,9}/\S+", c.get("reference", ""))
    if m:
        return norm_doi(m.group(0).rstrip(").,;")), "doi in reference text"
    rid = (c.get("ref_id") or "").replace("ref:", "")
    for r in meta.get("references_jats", []):
        if rid and r["id"] == rid and r.get("doi"):
            return norm_doi(r["doi"]), "JATS reference id"
    for r in meta.get("references_crossref", []):  # Crossref keys often end with the JATS id, e.g. 2916_CR1
        k = r.get("key") or ""
        if rid and r.get("doi") and (k == rid or k.endswith("_" + rid) or k.endswith("-" + rid)):
            return norm_doi(r["doi"]), "Crossref reference with the same id"
    text = c.get("reference") or c.get("label") or ""
    best, how = (0.0, None), ""
    for r in meta.get("references_crossref", []):
        if r.get("doi"):
            cand = r.get("title") or r.get("unstructured") or ""
            s = title_match(r["title"], text) if r.get("title") else title_match(cand, text) * 0.9
            if s > best[0]:
                best, how = (s, r["doi"]), "matched Crossref reference list"
    for r in meta.get("references_openalex", []):
        if r.get("doi"):
            s = title_match(r["title"], text)
            if s > best[0]:
                best, how = (s, r["doi"]), "matched OpenAlex references"
    if best[0] >= 0.7:
        return norm_doi(best[1]), how
    # last resort: search Crossref with the reference text and accept only a clear match of title, year and first author
    if len(text) >= 40:
        url = "https://api.crossref.org/works?" + urllib.parse.urlencode(
            {"query.bibliographic": text[:400], "rows": 3, "select": "DOI,title,issued,author"})
        req = urllib.request.Request(url, headers={"User-Agent": "ai-open-access-study/0.1"})
        items = None
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    items = json.loads(r.read().decode("utf-8"))["message"]["items"]
                break
            except (OSError, ValueError, KeyError):
                time.sleep(2 * (attempt + 1))
        if items is None:
            return "", "not resolved (Crossref search failed)"
        try:
            years = {int(y) for y in re.findall(r"(?<![0-9])(19[0-9]{2}|20[0-9]{2})(?![0-9])", text)}
            for it in items:
                t = (it.get("title") or [""])[0]
                y = ((it.get("issued") or {}).get("date-parts") or [[None]])[0][0]
                year_ok = not years or (y and any(abs(y - yy) <= 1 for yy in years))
                if title_match(t, text) >= 0.85 and year_ok and first_author_ok(it, text) and same_kind(t, text):
                    return norm_doi(it["DOI"]), "Crossref search by reference text"
        except (OSError, ValueError, KeyError):
            pass
    return "", "not resolved"


def oa_info(dois, meta):
    known = {r["doi"]: r for r in meta.get("references_openalex", []) if r.get("doi")}
    missing = [d for d in dois if d and d not in known]
    key = os.environ.get("OPENALEX_API_KEY")
    for i in range(0, len(missing), 50):
        params = {"filter": "doi:" + "|".join(missing[i:i + 50]), "per_page": 50,
                  "select": "id,doi,title,publication_year,open_access,authorships"}
        if key:
            params["api_key"] = key
        try:
            url = "https://api.openalex.org/works?" + urllib.parse.urlencode(params)
            req = urllib.request.Request(url, headers={"User-Agent": "ai-open-access-study/0.1"})
            with urllib.request.urlopen(req, timeout=60) as r:
                results = json.loads(r.read().decode("utf-8")).get("results", [])
            for w in results:
                d = norm_doi(w.get("doi"))
                known[d] = {"doi": d, "title": w.get("title"), "year": w.get("publication_year"),
                            "oa_status": (w.get("open_access") or {}).get("oa_status"),
                            "is_oa": (w.get("open_access") or {}).get("is_oa"),
                            "authors": [(x.get("author") or {}).get("display_name") or "" for x in w.get("authorships") or []]}
        except OSError:
            pass
    return known


def surnames(meta, cited):
    """Surnames of the article's and the cited authors. Many reference lists have no author names, so `cited`
    (the OpenAlex records of the cited papers) is used as well."""
    names = set(meta.get("authors") or [])
    for r in cited:
        names.update(n for n in r.get("authors") or [] if n)
    for r in meta.get("references_openalex", []):
        names.update(r.get("authors") or [])
    for r in meta.get("references_crossref", []):
        if r.get("author"):
            names.add(r["author"])
    out = set()
    for n in names:
        last = words(n.split(",")[0] if "," in n else (n.split() or [""])[-1])
        if last and len(last[-1]) >= 3 and last[-1] not in STOP:
            out.add(last[-1])
    return out


def is_name(word, text):
    """A word the article writes with a capital inside sentences and never in lower case ("Coulomb")."""
    w = re.escape(word)
    return bool(re.search(rf"[a-z,] {w}\b", text)) and not re.search(rf"\b{re.escape(word.lower())}\b", text)


def as_prompt(topic, text=""):
    t = topic.strip()
    first = re.match(r"\w*", t).group(0)
    if len(t) > 1 and not t[1].isupper() and not is_name(first, text):  # keep acronyms ("AI ...") and names as they are
        t = t[0].lower() + t[1:]
    return PREFIX + t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--prompts-dir", help="for test runs: also save a copy here")
    a = ap.parse_args()
    load_env()
    folder = Path(a.folder)
    meta = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
    draft = json.loads((folder / "prompts.draft.json").read_text(encoding="utf-8"))
    text = " ".join((folder / "text.md").read_text(encoding="utf-8").split()) if (folder / "text.md").exists() else ""
    errors, warnings = [], []
    article = {k: meta.get(k) for k in ("doi", "key", "field", "journal", "title", "publication_date")}
    targets = [folder / "prompts.json"]
    if a.prompts_dir:
        targets.append(Path(a.prompts_dir) / meta["field"] / f"{meta['key']}.json")

    def save(final):
        for p in targets:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(final, indent=1, ensure_ascii=False), encoding="utf-8")

    # an article that cannot give prompts (no literature review / no in-text citations) is recorded as excluded
    if draft.get("status") == "excluded":
        if not draft.get("exclude_reason"):
            print("ERROR   status is 'excluded' but 'exclude_reason' is empty")
            sys.exit(1)
        save({"article": article, "status": "excluded", "exclude_reason": draft["exclude_reason"], "prompts": []})
        print(f"EXCLUDED  {meta['doi']}: {draft['exclude_reason']} -> {', '.join(map(str, targets))}")
        return

    ps = draft.get("prompts", [])
    if len(ps) < MIN_PROMPTS:
        errors.append(f"only {len(ps)} prompts (at least {MIN_PROMPTS})")
    elif len(ps) > MAX_PROMPTS:
        errors.append(f"{len(ps)} prompts (at most {MAX_PROMPTS}): merge sub-topics")
    if [p.get("n") for p in ps] != list(range(1, len(ps) + 1)):
        errors.append("'n' must run 1, 2, 3 ... in the order the topics appear in the review")

    # resolve citations
    for p in ps:
        for c in p.get("cited", []):
            c["doi"], c["resolved_by"] = resolve(c, meta)
    info = oa_info({c["doi"] for p in ps for c in p.get("cited", []) if c["doi"]}, meta)
    for p in ps:
        for c in p.get("cited", []):
            i = info.get(c["doi"], {})
            c.update(title=i.get("title", ""), year=i.get("year"), oa_status=i.get("oa_status"), is_oa=i.get("is_oa"))

    names = surnames(meta, [info[d] for d in {c["doi"] for p in ps for c in p.get("cited", [])} if d in info])
    title_ws = words(meta.get("title"))
    src = norm_doi(meta["doi"])
    pages = []
    for p in ps:
        tag, t = f"P{p.get('n')}", (p.get("topic") or "").strip()
        ws = words(t)
        if not MIN_WORDS <= len(ws) <= MAX_WORDS:
            errors.append(f"{tag}: {len(ws)} words (allowed {MIN_WORDS}-{MAX_WORDS})")
        if t.endswith("?") or t.endswith("."):
            errors.append(f"{tag}: a topic (noun phrase), not a question or sentence")
        if t.lower().startswith(("write ", "what ", "how ", "which ", "why ")):
            errors.append(f"{tag}: give only the topic; it must complete '{PREFIX}...'")
        if p.get("type") not in TYPES:
            errors.append(f"{tag}: type must be one of {TYPES}")
        if t.lower().count(" and ") + t.count(",") >= 3:
            warnings.append(f"{tag}: lists 4 or more items; keep it simple")
        dois = {c["doi"] for c in p.get("cited", []) if c["doi"] and c["doi"] != src}
        need = 1 if p.get("type") == "theoretical" else MIN_DOIS
        if len(dois) < need:
            errors.append(f"{tag}: only {len(dois)} cited papers with a DOI (need {need}); "
                          "add the full reference text or DOI for each citation, or drop/merge the topic")
        elif len(dois) == 1:
            warnings.append(f"{tag}: theoretical topic with a single cited paper")
        unresolved = [c.get("label") or c.get("reference", "")[:40] for c in p.get("cited", []) if not c["doi"]]
        if unresolved:
            warnings.append(f"{tag}: citations without DOI (left out of ground truth): {unresolved}")
        failed = [c.get("label") for c in p.get("cited", []) if "search failed" in (c.get("resolved_by") or "")]
        if failed:
            warnings.append(f"{tag}: Crossref did not answer for {failed}; wait a minute and run again")
        for c in p.get("cited", []):
            if c["doi"] and (not re.fullmatch(r"10\.\d{4,9}/\S+", c["doi"]) or re.search(r".10\.\d{4,9}/", c["doi"])):
                errors.append(f"{tag}: malformed DOI for {c.get('label')}: {c['doi']}")
            elif c["doi"] and not c.get("title"):
                warnings.append(f"{tag}: DOI of {c.get('label')} not found in OpenAlex ({c['doi']}): check that it is right")
        if LEAK_WORDS.search(t):
            errors.append(f"{tag}: refers to the source paper ('{LEAK_WORDS.search(t).group(0)}')")
        hit = sorted(set(ws) & names)
        if hit:
            errors.append(f"{tag}: contains an author surname {hit} (if it is a concept word, rephrase)")
        if ngrams(ws, 6) & ngrams(title_ws, 6):
            errors.append(f"{tag}: copies 6+ words from the article title")
        elif ngrams(ws, 4) & ngrams(title_ws, 4):
            warnings.append(f"{tag}: shares 4 words in a row with the article title {sorted(ngrams(ws, 4) & ngrams(title_ws, 4))[:1]}")
        for c in p.get("cited", []):
            if ngrams(ws, 6) & ngrams(words(c.get("title")), 6):
                errors.append(f"{tag}: copies 6+ words from the title of the cited paper {c.get('label')}")
        para_ws = words(p.get("paragraph"))
        if ngrams(ws, 8) & ngrams(para_ws, 8):
            errors.append(f"{tag}: copies 8+ words from the paragraph {sorted(ngrams(ws, 8) & ngrams(para_ws, 8))[:1]}")
        elif ngrams(ws, 6) & ngrams(para_ws, 6):
            warnings.append(f"{tag}: shares 6 words with the paragraph {sorted(ngrams(ws, 6) & ngrams(para_ws, 6))[:1]}; fine if it is a common phrase")
        if re.search(r"\b(19|20)[0-9]{2}\b", t):
            errors.append(f"{tag}: contains a year")
        para = " ".join((p.get("paragraph") or "").split())
        if text and para[:80] and para[:80] not in text:
            warnings.append(f"{tag}: paragraph start not found word-for-word in text.md (check it was copied exactly)")
        m = re.match(r"\s*([0-9]+)", str(p.get("page") or ""))
        pages.append(int(m.group(1)) if m else None)
        if "<!-- page" in text and not m:
            warnings.append(f"{tag}: no page given (PDF article)")
    known = [x for x in pages if x is not None]
    if known != sorted(known):
        warnings.append("pages are not in increasing order: keep the topics in the order of the review")
    for p1, p2 in combinations(ps, 2):
        c1, c2 = content(p1.get("topic")), content(p2.get("topic"))
        sim = len(c1 & c2) / len(c1 | c2) if c1 and c2 else 0
        if sim > 0.7:
            errors.append(f"P{p1.get('n')} and P{p2.get('n')} are nearly the same topic; merge them")
        elif sim > 0.5:
            warnings.append(f"P{p1.get('n')} and P{p2.get('n')} are worded alike; check they are different topics")
        d1 = {c["doi"] for c in p1.get("cited", []) if c["doi"]}
        d2 = {c["doi"] for c in p2.get("cited", []) if c["doi"]}
        if d1 and d2 and len(d1 & d2) / min(len(d1), len(d2)) > 0.5:
            warnings.append(f"P{p1.get('n')} and P{p2.get('n')} share most of their cited papers; fine if they are different ideas")

    for e in errors:
        print("ERROR  ", e)
    for w in warnings:
        print("WARNING", w)
    if errors:
        print(f"\n{len(errors)} error(s): fix prompts.draft.json and run again.")
        sys.exit(1)

    final = {"article": article, "lit_review_sections": draft.get("lit_review_sections", []),
             "notes": draft.get("notes", ""), "status": "ok", "prompt_template": PREFIX + "<topic>",
             "warnings": warnings, "prompts": []}
    for p in ps:
        final["prompts"].append({
            "prompt_id": f"{meta['key']}-p{p.get('n')}", "n": p.get("n"), "topic": p.get("topic"),
            "prompt": as_prompt(p.get("topic") or "", text), "type": p.get("type"), "section": p.get("section"),
            "page": p.get("page", ""), "paragraph": p.get("paragraph"),
            "ground_truth": [c for c in p.get("cited", []) if c["doi"] and c["doi"] != src],
            "unresolved_citations": [c for c in p.get("cited", []) if not c["doi"]]})
    save(final)
    gt = [c for p in final["prompts"] for c in p["ground_truth"]]
    print(f"SAVED  {len(final['prompts'])} prompts, {len(gt)} cited papers "
          f"({sum(1 for c in gt if c.get('is_oa'))} OA) -> {', '.join(map(str, targets))}")


if __name__ == "__main__":
    main()
