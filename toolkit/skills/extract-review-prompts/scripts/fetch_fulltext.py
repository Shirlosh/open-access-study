"""Get an article's full text through each publisher's official route for scripts.

Publishers block ordinary scripted downloads (403), even for open-access articles,
but most offer a text-and-data-mining (TDM) route. This module tries, in order:

  1. Europe PMC (free, no key) - life-science articles with a PMC copy
  2. the publisher's own TDM API, when we have one for that publisher:
       Elsevier  -> ELSEVIER_API_KEY in .env (free, https://dev.elsevier.com)
       Wiley     -> WILEY_TDM_TOKEN in .env (free for researchers, Wiley TDM page)
  3. the text-mining links the publisher registers in Crossref (XML first, then PDF)
  4. the open-access PDF links in OpenAlex
  5. other PDF links in Crossref, only for CC-licensed open-access articles

Keys are read from the environment (.env, loaded by the caller). They are never printed.

Each route returns ("xml"|"jats"|"elsevier"|"pdf", bytes, source) or None.
fetch() returns (result, tried) where tried lists every route with its outcome,
so the caller can say exactly what is missing (e.g. "needs ELSEVIER_API_KEY").

Standalone check (downloads nothing to disk):
    python fetch_fulltext.py <doi> [<doi> ...]
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

# An honest identity: say what we are. Never pretend to be a browser.
UA = "ai-open-access-study/1.0 (academic text-mining research script)"

ELSEVIER_MEMBER, WILEY_MEMBER = "78", "311"


def _get(url, headers=None, timeout=60):
    h = {"User-Agent": UA, **(headers or {})}
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout) as r:
                return r.status, r.read(), r.headers.get("content-type", "")
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and i < 2:
                time.sleep(3 * (i + 1))
                continue
            return e.code, b"", ""
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if i == 2:
                return 0, b"", ""
            time.sleep(3)


def _is_pdf(b):
    return b[:5] == b"%PDF-"


def _is_jats(b):
    return b"<article" in b[:5000] and b"<body" in b


# ---------- routes ----------

def europepmc(doi, work):
    pmcid = ((work or {}).get("ids") or {}).get("pmcid")
    if not pmcid:
        return None, "no PMC copy"
    pmc = "PMC" + pmcid.rstrip("/").rsplit("/", 1)[-1].replace("PMC", "")
    st, b, _ = _get(f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmc}/fullTextXML")
    if st == 200 and _is_jats(b):
        return ("jats", b, f"Europe PMC {pmc}"), "ok"
    return None, f"HTTP {st}"


def elsevier(doi, work, member):
    if member != ELSEVIER_MEMBER:
        return None, "not Elsevier"
    key = os.environ.get("ELSEVIER_API_KEY")
    if not key:
        return None, "needs ELSEVIER_API_KEY in .env (free key from https://dev.elsevier.com)"
    h = {"X-ELS-APIKey": key, "Accept": "text/xml"}
    if os.environ.get("ELSEVIER_INSTTOKEN"):
        h["X-ELS-Insttoken"] = os.environ["ELSEVIER_INSTTOKEN"]
    st, b, _ = _get("https://api.elsevier.com/content/article/doi/" + urllib.parse.quote(doi, safe="/") + "?view=FULL", h)
    if st == 200 and b"<ce:sections" in b:
        return ("elsevier", b, "Elsevier Article Retrieval API"), "ok"
    if st == 200:
        return None, "Elsevier API returned no full text (abstract only: key may lack entitlement)"
    return None, f"Elsevier API HTTP {st}" + (" (key not accepted)" if st in (401, 403) else "")


def wiley(doi, work, member):
    if member != WILEY_MEMBER:
        return None, "not Wiley"
    tok = os.environ.get("WILEY_TDM_TOKEN")
    if not tok:
        return None, "needs WILEY_TDM_TOKEN in .env (free researcher token, Wiley TDM page)"
    st, b, _ = _get("https://api.wiley.com/onlinelibrary/tdm/v1/articles/" + urllib.parse.quote(doi, safe=""),
                    {"Wiley-TDM-Client-Token": tok})
    if st == 200 and _is_pdf(b):
        return ("pdf", b, "Wiley TDM API"), "ok"
    return None, f"Wiley TDM API HTTP {st}"


def crossref_tdm(doi, work, member, links):
    tdm = [l for l in links if l.get("intended-application") == "text-mining"]
    if not tdm:
        return None, "publisher registers no text-mining link in Crossref"
    if member == ELSEVIER_MEMBER:
        return None, "Elsevier links need the API key (see elsevier route)"
    order = sorted(tdm, key=lambda l: 0 if "xml" in (l.get("content-type") or "") else 1)
    out = []
    for l in order:
        st, b, _ = _get(l["URL"])
        if st == 200 and _is_jats(b):
            return ("jats", b, l["URL"]), "ok"
        if st == 200 and _is_pdf(b):
            return ("pdf", b, l["URL"]), "ok"
        out.append(f"{l.get('content-type')}: HTTP {st}" + (" (not the article)" if st == 200 else ""))
    return None, "; ".join(out)


def crossref_oa_pdf(doi, work, member, links):
    """Other PDF links in Crossref (e.g. 'similarity-checking'), only for CC-licensed open-access articles."""
    oa_ = (work or {}).get("open_access") or {}
    lic = ((work or {}).get("best_oa_location") or {}).get("license") or ""
    if not oa_.get("is_oa") or not lic.startswith("cc"):
        return None, "skipped: not a CC-licensed OA article"
    urls = [l["URL"] for l in links if l.get("intended-application") != "text-mining"
            and ("pdf" in l["URL"].lower() or "pdf" in (l.get("content-type") or ""))]
    if not urls:
        return None, "no other PDF link in Crossref"
    out = []
    for u in dict.fromkeys(urls):
        st, b, _ = _get(u)
        if st == 200 and _is_pdf(b):
            return ("pdf", b, u), "ok"
        out.append(f"HTTP {st}" + (" (not a PDF)" if st == 200 else ""))
    return None, "; ".join(out)


def openalex_pdf(doi, work):
    locs = [(work or {}).get("best_oa_location") or {}] + ((work or {}).get("locations") or [])
    urls = list(dict.fromkeys(l.get("pdf_url") for l in locs if l.get("pdf_url")))
    if not urls:
        return None, "no OA PDF link"
    out = []
    for u in urls:
        st, b, _ = _get(u)
        if st == 200 and _is_pdf(b):
            return ("pdf", b, u), "ok"
        out.append(f"HTTP {st}" + (" (not a PDF)" if st == 200 else ""))
    return None, "; ".join(out)


def crossref_info(doi):
    st, b, _ = _get("https://api.crossref.org/works/" + urllib.parse.quote(doi, safe="/"))
    if st != 200:
        return "", "", []
    m = json.loads(b)["message"]
    return m.get("member", ""), m.get("publisher", ""), m.get("link", [])


def fetch(doi, work=None):
    """Try every route in order; return (result or None, publisher, tried)."""
    member, publisher, links = crossref_info(doi)
    routes = [("Europe PMC", lambda: europepmc(doi, work)),
              ("Elsevier API", lambda: elsevier(doi, work, member)),
              ("Wiley TDM", lambda: wiley(doi, work, member)),
              ("Crossref TDM links", lambda: crossref_tdm(doi, work, member, links)),
              ("OpenAlex OA PDF", lambda: openalex_pdf(doi, work)),
              ("Crossref PDF link (CC OA)", lambda: crossref_oa_pdf(doi, work, member, links))]
    tried = []
    for name, fn in routes:
        res, why = fn()
        if why.startswith("not "):
            continue  # route is for another publisher
        tried.append((name, why))
        if res:
            return res, publisher, tried
    return None, publisher, tried


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from prepare_article import load_env, oa
    load_env()
    for d in sys.argv[1:]:
        d = d.replace("https://doi.org/", "").lower()
        res, pub, tried = fetch(d, oa(f"works/doi:{d}"))
        print(f"{d}  [{pub}]  ->  {'GOT ' + res[0] + ' from ' + res[2] if res else 'NOT FOUND'}")
        for name, why in tried:
            print(f"    {name:20s} {why}")
