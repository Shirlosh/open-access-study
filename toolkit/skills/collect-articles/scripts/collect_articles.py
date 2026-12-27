"""Collect candidate articles for each journal from OpenAlex (+ Crossref dates).

Usage:
  python collect_articles.py <journals_dir> <out_dir> [--since 2026-08-01] [--per-journal 10]
                             [--issn 2451-9588,1059-0560] [--field psychology] [--recheck]

<journals_dir>: one <field>.xlsx per field (filtered JCR exports).
For each journal it keeps OA research articles first published on or after --since,
drops those with an earlier version (preprint) before --since, ranks by citations
(newer first on ties) and marks the top --per-journal as chosen.

--recheck: do not collect again. Check the already chosen articles in <out_dir> once more, drop the
ones that fail, and give each free place to the journal's next most cited article that passes.

Writes <out_dir>/<field>.xlsx (every article checked, chosen yes/no + reason)
and <out_dir>/report.md (counts per journal).
Without a key OpenAlex gives a small free daily budget shared by everyone on the same network.
For a full run set OPENALEX_API_KEY (free key from https://openalex.org/settings/api).
"""
import argparse
import difflib
import json
import os
import re
import sys
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font

sys.stdout.reconfigure(encoding="utf-8")

OPENALEX = "https://api.openalex.org"
CROSSREF = "https://api.crossref.org/works/"
UA = "ai-open-access-study/0.1 (research script)"
# repositories whose copies are preprints (earlier versions of the article)
PREPRINT_SERVERS = re.compile(
    r"arxiv|biorxiv|medrxiv|ssrn|psyarxiv|osf|research square|preprints\.org|edarxiv|socarxiv|"
    r"techrxiv|chemrxiv|engrxiv|eartharxiv|authorea|zenodo|repec|nber|econstor|hal\b", re.I)
SELECT = ("id,doi,title,publication_date,created_date,type,language,open_access,cited_by_count,"
          "referenced_works_count,locations,authorships,abstract_inverted_index,primary_topic")


def load_env():
    """Read KEY=value lines from the project's .env (if any) into os.environ, without overriding."""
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


def get_json(url, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if i == tries - 1:
                if e.code in (401, 429) and "openalex" in url:
                    raise SystemExit("OpenAlex refused the request (free daily budget used up?). "
                                     "Set OPENALEX_API_KEY (free key: https://openalex.org/settings/api) and run again.")
                raise
            time.sleep(5 * (i + 1))
            continue
        except (urllib.error.URLError, TimeoutError):
            if i == tries - 1:
                raise
        time.sleep(2 ** i)


def oa_url(path, **params):
    key = os.environ.get("OPENALEX_API_KEY")
    if key:
        params["api_key"] = key
    return f"{OPENALEX}/{path}?{urllib.parse.urlencode(params)}"


def read_journals(journals_dir, field_filter=None, issn_filter=None):
    out = []
    for path in sorted(Path(journals_dir).glob("*.xlsx")):
        if path.name.startswith("~$") or (field_filter and path.stem != field_filter):
            continue
        rows = list(load_workbook(path, read_only=True).active.iter_rows(values_only=True))
        h = next(i for i, r in enumerate(rows) if r and r[0] == "Journal name")
        header = [str(v).strip() if v else "" for v in rows[h]]
        for r in rows[h + 1:]:
            rec = dict(zip(header, ["" if v is None else str(v).strip() for v in r]))
            if not rec.get("Journal name") or not rec.get("Category"):
                continue
            issns = [x for x in (rec.get("eISSN"), rec.get("ISSN")) if x and x.upper() != "N/A"]
            if issn_filter and not set(issns) & issn_filter:
                continue
            jif = next((v for k, v in rec.items() if k.endswith("JIF")), "")
            out.append({"field": path.stem, "journal": rec["Journal name"], "issns": issns, "jif": jif})
    return out


def find_source(issns):
    for issn in issns:
        d = get_json(oa_url(f"sources/issn:{issn}", select="id,display_name"))
        if d:
            return d["id"].rsplit("/", 1)[-1], d["display_name"]
    return None, None


def year_only(d):
    """OpenAlex gives some journals' articles only a year (shown as YYYY-01-01)."""
    return bool(d) and d.endswith("-01-01")


def fetch_works(source_id, since):
    """OA research articles dated on/after `since`, plus year-only dated ones whose OpenAlex record is new."""
    flt = f"primary_location.source.id:{source_id},from_publication_date:{since[:4]}-01-01,type:article,is_oa:true"
    # page numbers, not cursor: cursor paging needs an API key; pages cover up to 10,000 results
    works, page = [], 1
    while True:
        d = get_json(oa_url("works", filter=flt, select=SELECT, per_page=200, page=page))
        works += d["results"]
        if not d["results"] or len(works) >= d["meta"]["count"]:
            return [w for w in works
                    if (w.get("publication_date") or "") >= since
                    or (year_only(w.get("publication_date")) and (w.get("created_date") or "")[:10] >= since)]
        page += 1


def abstract(inv):
    if not inv:
        return ""
    pos = sorted((p, w) for w, ps in inv.items() for p in ps)
    return " ".join(w for _, w in pos)


_CROSSREF = {}


def norm_doi(doi):
    return re.sub(r"^https?://(dx\.)?doi\.org/", "", (doi or "").strip(), flags=re.I).lower()


def crossref_record(doi):
    """Crossref record of a DOI ({} if Crossref does not have it), cached."""
    doi = norm_doi(doi)
    if doi not in _CROSSREF:
        _CROSSREF[doi] = (get_json(CROSSREF + urllib.parse.quote(doi)) or {}).get("message") or {}
    return _CROSSREF[doi]


def crossref_dates(doi):
    """Earliest Crossref date (DOI registered or online; else print/issue), as YYYY-MM-DD.
    Dates given only as a year are ignored (too vague)."""
    if not doi:
        return (None, ""), ""
    m = crossref_record(doi)
    if not m:
        return (None, ""), ""
    def get(keys):
        out = []
        for k in keys:
            parts = (m.get(k) or {}).get("date-parts", [[None]])[0]
            if parts and parts[0] and len(parts) >= 2:
                y, mo, d = (parts + [1])[:3]
                out.append((date(y, mo or 1, d or 1).isoformat(), k))
        return out
    # DOI registration and online dates are per article; print / "published" can be a volume or issue
    # date (e.g. January for a whole-year volume), so use them only when the others are missing
    dates = get(("created", "published-online")) or get(("published-print", "published"))
    return (min(dates) if dates else (None, "")), m.get("type", "")


# DataCite kinds that are a paper; the others (Dataset, Software, study registrations, ...) are not earlier versions
PAPER_KINDS = {"Text", "Preprint", "JournalArticle", "ConferencePaper", "Report", "Dissertation", "BookChapter"}
NOT_A_PAPER = "not a paper"


def copy_date(ref):
    """When a copy (link or DOI) was first online: YYYY-MM-DD, "" if unknown, or NOT_A_PAPER (data, code, ...)."""
    ref = urllib.parse.unquote(ref or "")
    m = (re.search(r"arxiv\.org/(?:abs|pdf)/(\d{2})(\d{2})\.\d{4,5}", ref, re.I)
         or re.search(r"10\.48550/arxiv\.(\d{2})(\d{2})\.\d{4,5}", ref, re.I))
    if m:
        return f"20{m.group(1)}-{m.group(2)}-01"
    m = re.search(r"10\.(?:1101|64898)/(20\d\d)\.(\d\d)\.(\d\d)\.", ref)  # bioRxiv, medRxiv
    if m:
        return "-".join(m.groups())
    m = re.search(r"\bhal\.[a-z.]+/([a-z]+-\d+)", ref) or re.search(r"\b(hal-\d+)", ref)
    if m:
        d = get_json(f"https://api.archives-ouvertes.fr/search/?q=halId_s:{m.group(1)}&fl=submittedDate_s&wt=json")
        docs = ((d or {}).get("response") or {}).get("docs") or [{}]
        return (docs[0].get("submittedDate_s") or "")[:10]
    m = re.search(r"zenodo\.org/records?/(\d+)", ref)
    if m:
        d = get_json(f"https://zenodo.org/api/records/{m.group(1)}") or {}
        kind = ((d.get("metadata") or {}).get("resource_type") or {}).get("type") or ""
        return NOT_A_PAPER if kind and kind != "publication" else (d.get("created") or "")[:10]
    m = re.search(r"^https?://osf\.io/(\w+)", ref)
    if m:
        d = (get_json(f"https://api.osf.io/v2/guids/{m.group(1)}/") or {}).get("data") or {}
        if d.get("type") in ("nodes", "registrations", "files"):  # a project with materials, or a study plan
            return NOT_A_PAPER
        return ((d.get("attributes") or {}).get("date_created") or "")[:10]
    m = re.search(r"10\.\d{4,9}/\S+", ref)
    if not m:
        return ""
    doi = norm_doi(m.group(0))
    rec = crossref_record(doi)
    if rec:
        dates = []
        for k in ("posted", "created", "published-online"):
            parts = (rec.get(k) or {}).get("date-parts", [[None]])[0]
            if len(parts) == 3 and parts[0]:
                dates.append(date(*parts).isoformat())
        return min(dates) if dates else ""
    att = ((get_json("https://api.datacite.org/dois/" + urllib.parse.quote(doi)) or {}).get("data") or {}).get("attributes")
    if att:
        kind = (att.get("types") or {}).get("resourceTypeGeneral") or ""
        if kind and kind not in PAPER_KINDS:
            return NOT_A_PAPER
        return (att.get("created") or att.get("registered") or "")[:10]
    return ""


def letters(text):
    text = unicodedata.normalize("NFKD", text or "")
    return "".join(c for c in text.casefold() if c.isalnum())


def surnames(work):
    names = [((a.get("author") or {}).get("display_name") or "").split() for a in work.get("authorships") or []]
    return {letters(n[-1]) for n in names if n}


def same_title(a, b):
    a, b = letters(a), letters(b)
    return bool(a and b) and (a == b or difflib.SequenceMatcher(None, a, b, autojunk=False).ratio() >= 0.9)


def plain_title(title):
    t = re.sub(r"\$+[^$]*\$+|<[^>]+>", " ", title or "")
    return " ".join(re.sub(r"[^\w\s'-]", " ", re.sub("[\u2018\u2019\u02bc]", "'", t)).split())


_SEARCH = threading.Lock()


def crossref_twins(work):
    """Preprints in Crossref with the same title and an author in common (free; one search a second is allowed)."""
    q = plain_title(work.get("title"))
    if not q:
        return []
    with _SEARCH:
        time.sleep(1)
        d = get_json("https://api.crossref.org/works?" + urllib.parse.urlencode(
            {"query.bibliographic": q, "filter": "type:posted-content", "rows": 5, "select": "DOI,title,author"}))
    out = []
    for m in ((d or {}).get("message") or {}).get("items", []):
        authors = {letters((x.get("family") or x.get("name") or "").split(" ")[-1]) for x in m.get("author") or []}
        if any(same_title(t, work.get("title")) for t in m.get("title") or []) and authors & surnames(work):
            out.append(("same paper, preprint " + m["DOI"], copy_date(m["DOI"])))
    return [(n, d) for n, d in out if d != NOT_A_PAPER]


def openalex_twins(work, records=None):
    """Other OpenAlex records with the same title and an author in common. Each search costs $0.001 of the
    OpenAlex budget ($1 a day is free), so it is run on the final selection only (--check-titles)."""
    if records is None:
        q = plain_title(work.get("title"))
        records = (get_json(oa_url("works", filter="title.search:" + q, per_page=15,
                                   select="id,doi,title,type,publication_date,created_date,locations,authorships"))
                   or {}).get("results", []) if q else []
    skip = ("dataset", "software", "peer-review", "other", "supplementary-materials", "erratum", "paratext")
    out = []
    for w in records:
        if (w["id"] == work["id"] or norm_doi(w.get("doi")) == norm_doi(work.get("doi")) or w.get("type") in skip
                or not same_title(w.get("title"), work.get("title")) or not surnames(w) & surnames(work)):
            continue
        d = w.get("publication_date") or ""
        if not d or year_only(d):
            d = (w.get("created_date") or "")[:10]
        ref = next((l.get("landing_page_url") for l in w.get("locations") or []
                    if re.search("arxiv", l.get("landing_page_url") or "", re.I)), None) or w.get("doi") or ""
        own = copy_date(ref)
        if own != NOT_A_PAPER:
            out.append((f"same paper, {w.get('type')} {norm_doi(w.get('doi')) or w['id']}", own or d))
    return out


def preprints(work):
    """Return list of (server, date or '') for the other copies of the work that are earlier-version candidates.
    Sources: the copies OpenAlex lists for the article and the preprint link the publisher gave Crossref."""
    found, unknown = [], []

    def add(name, ref):
        d = copy_date(ref)
        if d != NOT_A_PAPER:
            (found if d else unknown).append((name, d))

    for loc in work.get("locations") or []:
        name = (loc.get("source") or {}).get("display_name") or ""
        url = loc.get("landing_page_url") or ""
        if loc.get("version") == "publishedVersion" or not (PREPRINT_SERVERS.search(name) or PREPRINT_SERVERS.search(url)):
            continue
        add(name or url, url)
    for kind, links in (crossref_record(work.get("doi")).get("relation") or {}).items():
        if kind == "has-preprint":
            for x in links:
                add("Crossref preprint link " + x.get("id", ""), x.get("id", ""))
    # a second link to a server that already has a date (osf.io/xyz next to its DOI) adds nothing
    dated = {n.split(" (")[0].casefold() for n, _ in found}
    found += [u for u in unknown if u[0].split(" (")[0].casefold() not in dated]
    return sorted(set(found), key=lambda x: (x[1] or "9", x[0]))


_AGENCY = {}


def doi_agency(doi):
    """DOI registration agency (Crossref, DataCite, Airiti, mEDRA, ...) for the DOI's prefix, cached."""
    prefix = (doi or "").replace("https://doi.org/", "").split("/")[0]
    if prefix and prefix not in _AGENCY:
        d = get_json("https://doi.org/doiRA/" + prefix)
        _AGENCY[prefix] = (d or [{}])[0].get("RA", "") if isinstance(d, list) else ""
    return _AGENCY.get(prefix, "")


def check(work, since):
    """Return (earliest_date, problems list, info dict)."""
    (cr_date, cr_kind), cr_type = crossref_dates(work.get("doi"))
    oa_date = work.get("publication_date") or ""
    # an OpenAlex year-only date (YYYY-01-01) is a placeholder: use Crossref, else the OpenAlex record date
    if year_only(oa_date):
        oa_date = "" if cr_date else (work.get("created_date") or "")[:10]
    dates = [d for d in (oa_date, cr_date) if d]
    earliest = min(dates) if dates else ""
    problems = []
    if earliest and earliest < since:
        problems.append(f"published before cutoff ({earliest})")
    pre = preprints(work)
    early = [f"{s} {d[:7]}" for s, d in pre if d and d < since]
    if early:
        problems.append("preprint before cutoff: " + ", ".join(early))
    undated = [s for s, d in pre if not d]
    if undated and not early:
        problems.append("earlier version possible, date unknown: " + ", ".join(undated))
    created = (work.get("created_date") or "")[:10]
    if created and created < since and not early:
        problems.append(f"OpenAlex had a record before cutoff ({created}), likely an earlier version")
    if not cr_type:
        # not in Crossref: a DataCite DOI is a repository/dataset record (e.g. Zenodo) filed under the journal
        # by OpenAlex; other agencies (Airiti, mEDRA, JaLC, ...) register real journal articles
        ra = doi_agency(work.get("doi"))
        if ra == "DataCite":
            problems.append("repository record (DataCite DOI), not a journal article")
    elif cr_type != "journal-article":
        problems.append(f"Crossref type is {cr_type}")
    if not problems:  # last, because it is slow: a preprint nobody linked to the article
        more = crossref_twins(work)
        pre += more
        early = [f"{s} {d[:7]}" for s, d in more if d and d < since]
        if early:
            problems.append("preprint before cutoff: " + ", ".join(early))
    info = {
        "crossref_first_date": f"{cr_date} ({cr_kind})" if cr_date else "",
        "preprints": "; ".join(f"{s} {d[:7]}".strip() for s, d in pre),
        "openalex_created": created,
    }
    return earliest, problems, info


COLUMNS = ["field", "journal", "JIF", "chosen", "reason", "rank", "doi", "title", "earliest_date",
           "openalex_pub_date", "crossref_first_date", "openalex_created", "oa_status", "oa_url",
           "citations", "references", "preprints", "title_checked", "language", "topic", "abstract", "openalex_id"]


def write_excel(by_field, out_dir):
    for field, rows in by_field.items():
        wb = Workbook()
        ws = wb.active
        ws.title = field[:31]
        ws.append(COLUMNS)
        for c in ws[1]:
            c.font = Font(bold=True)
        for r in rows:
            ws.append([r.get(c, "") for c in COLUMNS])
        ws.freeze_panes = "A2"
        wb.save(out_dir / f"{field}.xlsx")


def write_report(report, out_dir, since, n):
    """report: list of (journal dict, OpenAlex name or note, OA articles, chosen, dropped)."""
    lines = [f"# Collected articles (cutoff {since}, run {date.today().isoformat()})", "",
             f"Up to {n} OA research articles per journal, first published on or after {since}, "
             "with no earlier version (preprint) before that date. "
             "A journal that has fewer gives what it has; none are added from elsewhere.", "",
             "## Summary per field", "",
             f"| Field | Journals | Journals with {n} | Journals with fewer | Journals with none | Articles chosen |",
             "|---|---|---|---|---|---|"]
    fields = sorted({j["field"] for j, *_ in report})
    for f in fields:
        rs = [r for r in report if r[0]["field"] == f]
        lines.append(f"| {f} | {len(rs)} | {sum(r[3] >= n for r in rs)} | {sum(0 < r[3] < n for r in rs)} "
                     f"| {sum(r[3] == 0 for r in rs)} | {sum(r[3] for r in rs)} |")
    lines.append(f"| **total** | {len(report)} | {sum(r[3] >= n for r in report)} | "
                 f"{sum(0 < r[3] < n for r in report)} | {sum(r[3] == 0 for r in report)} | {sum(r[3] for r in report)} |")
    short = [r for r in report if r[3] < n]
    lines += ["", f"## Journals with fewer than {n}", ""]
    if short:
        lines += ["| Field | Journal | OA research articles since cutoff | Dropped | Chosen | Note |", "|---|---|---|---|---|---|"]
        for j, sname, cnt, chosen, skipped in short:
            note = sname if sname in ("not found in OpenAlex",) or sname.startswith("error") else (
                "no OA research articles since cutoff" if cnt == 0 else "not enough after dropping earlier versions"
                if cnt >= n else "few OA research articles since cutoff")
            lines.append(f"| {j['field']} | {j['journal']} | {cnt} | {skipped} | {chosen} | {note} |")
    else:
        lines.append("None.")
    lines += ["", "## All journals", "",
              "| Field | Journal | OpenAlex name | OA research articles since cutoff | Dropped (date/preprint) | Chosen |",
              "|---|---|---|---|---|---|"]
    for j, sname, n_, chosen, skipped in report:
        flag = " **(fewer than %d)**" % n if chosen < n else ""
        lines.append(f"| {j['field']} | {j['journal']} | {sname} | {n_} | {skipped} | {chosen}{flag} |")
    (out_dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


NEXT = "not in top by citations"
UNSURE = ("check failed", "earlier version possible, date unknown")  # looked at again in every recheck


def read_candidates(out_dir, field_filter=None):
    fields = {}
    for path in sorted(out_dir.glob("*.xlsx")):
        if not path.name.startswith("~$") and (not field_filter or path.stem == field_filter):
            rows = list(load_workbook(path, read_only=True).active.iter_rows(values_only=True))
            fields[path.stem] = [dict(zip(rows[0], r)) for r in rows[1:]]
    return fields


def check_titles(out_dir, since, selected):
    """Search OpenAlex for other records of each selected article and drop those with an earlier one.
    Articles already searched (column title_checked) are skipped, so a repeat costs nothing."""
    rows = list(load_workbook(selected, read_only=True).active.iter_rows(values_only=True))
    wanted = {r[rows[0].index("doi")] for r in rows[1:]}
    fields = read_candidates(out_dir)
    todo = [r for rs in fields.values() for r in rs if r["doi"] in wanted and r["chosen"] == "yes" and not r.get("title_checked")]
    print(f"{len(todo)} of {len(wanted)} selected articles to search (about ${len(todo) / 1000:.2f} of OpenAlex budget)")

    def one(r):
        try:
            w = get_json(oa_url("works/doi:" + urllib.parse.quote(norm_doi(r["doi"])), select=SELECT))
            early = [f"{s} {d[:7]}" for s, d in openalex_twins(w) if d and d < since]
        except (SystemExit, Exception) as e:
            print(f"!! {r['doi']}: not searched ({e})")
            return
        r["title_checked"] = date.today().isoformat()
        if early:
            r.update(chosen="no", rank="", reason="preprint before cutoff: " + ", ".join(early))
            print(f"dropped {r['field']} {r['doi']}: {', '.join(early)}")

    with ThreadPoolExecutor(8) as ex:
        list(ex.map(one, todo))
    write_excel(fields, out_dir)
    print("Now run pick-distinct-articles with --keep, then this check again." if
          any(str(r["reason"]).startswith("preprint") for r in todo) else "No earlier versions found.")


def recheck(out_dir, since, n, field_filter=None, unsure_only=False):
    """Check the chosen articles again, drop the ones that fail, refill each journal from its own ranked list."""
    fields = read_candidates(out_dir, field_filter)
    journals = {}
    for f, rows in fields.items():
        for r in rows:
            journals.setdefault((f, r["journal"]), []).append(r)
    def test(r):
        w = get_json(oa_url("works/doi:" + urllib.parse.quote(norm_doi(r["doi"])), select=SELECT))  # one by one is free
        if not w:
            return "", ["not in OpenAlex any more"], {}
        return check(w, since)

    def one_journal(rows):
        if unsure_only and not any(str(r["reason"]).startswith(UNSURE) for r in rows):
            return sum(r["chosen"] == "yes" for r in rows), [], []
        chosen, dropped, added = 0, [], []
        for r in rows:
            was = r["chosen"] == "yes"
            if not was and r["reason"] != NEXT and not str(r["reason"]).startswith(UNSURE):
                continue
            if chosen >= n:
                if was:
                    r.update(chosen="no", rank="", reason=NEXT)
                continue
            if not r["doi"]:
                r["reason"] = "no DOI (cannot check dates or references)"
                continue
            try:
                earliest, problems, info = test(r)
            except Exception as e:
                earliest, problems, info = r.get("earliest_date") or "", [f"check failed: {e}"], {}
            r.update(info, earliest_date=earliest)
            if r.get("language") and r["language"] != "en":
                problems.append(f"language {r['language']}")
            if problems:
                r.update(chosen="no", rank="", reason="; ".join(problems))
                if was:
                    dropped.append(r)
                continue
            chosen += 1
            r.update(chosen="yes", reason="OA research article after cutoff", rank=chosen)
            if not was:
                added.append(r)
        print(f"{rows[0]['field']:16} {rows[0]['journal'][:50]:50} chosen: {chosen:2} dropped: {len(dropped)} added: {len(added)}", flush=True)
        return chosen, dropped, added

    with ThreadPoolExecutor(6) as ex:
        results = dict(zip(journals, ex.map(one_journal, journals.values())))
    write_excel(fields, out_dir)
    dropped = [r for _, d, _ in results.values() for r in d]
    print(f"checked again: dropped {len(dropped)}, added {sum(len(x[2]) for x in results.values())}")
    failed = [r for rows in fields.values() for r in rows if "check failed" in str(r["reason"])]
    if failed:
        print(f"!! {len(failed)} could not be checked: " + ", ".join(r["doi"] for r in failed))

    # the report's journal list also has the journals without articles: take it from the last report
    report, table = [], (out_dir / "report.md").read_text(encoding="utf-8").split("## All journals")[1]
    for line in table.splitlines():
        c = [x.strip() for x in line.strip().strip("|").split(" | ")]
        if len(c) != 6 or not c[3].isdigit():
            continue
        key = (c[0], c[1])
        if key in journals:
            rows = journals[key]
            skipped = sum(1 for r in rows if r["chosen"] == "no" and r["reason"] != NEXT)
            report.append(({"field": c[0], "journal": c[1]}, c[2], len(rows), results[key][0], skipped))
        else:
            report.append(({"field": c[0], "journal": c[1]}, c[2], int(c[3]), int(c[5].split()[0]), int(c[4])))
    write_report(report, out_dir, since, n)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("journals_dir")
    ap.add_argument("out_dir")
    ap.add_argument("--since", default="2026-08-01")
    ap.add_argument("--per-journal", type=int, default=10)
    ap.add_argument("--issn", help="comma-separated ISSNs to run only these journals")
    ap.add_argument("--field", help="run only this field")
    ap.add_argument("--unsure", action="store_true", help="with --recheck: only journals where a check failed or a date was unknown")
    ap.add_argument("--recheck", action="store_true", help="check the chosen articles in out_dir again and refill")
    ap.add_argument("--check-titles", metavar="SELECTED_XLSX", help="search OpenAlex for earlier records of the selected articles")
    a = ap.parse_args()
    load_env()
    print("OpenAlex API key:", "found" if os.environ.get("OPENALEX_API_KEY") else "not set (small shared daily budget)")
    out_dir = Path(a.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    if a.check_titles:
        check_titles(out_dir, a.since, a.check_titles)
        return
    if a.recheck:
        recheck(out_dir, a.since, a.per_journal, a.field, a.unsure)
        return
    issn_filter = set(a.issn.split(",")) if a.issn else None
    journals = read_journals(a.journals_dir, a.field, issn_filter)

    by_field, report = {}, []
    for j in journals:
        try:
            sid, sname = find_source(j["issns"])
        except Exception as e:
            sid, sname = None, None
            print(f"!! {j['journal']}: {e}")
        if not sid:
            report.append((j, "not found in OpenAlex", 0, 0, 0))
            print(f"!! {j['journal']}: not found in OpenAlex")
            continue
        try:
            works = fetch_works(sid, a.since)
        except Exception as e:  # keep going; the journal is listed in the report
            report.append((j, f"error: {e}", 0, 0, 0))
            print(f"!! {j['journal']}: {e}")
            continue
        # most cited first; on ties, newer first
        works.sort(key=lambda w: (-(w.get("cited_by_count") or 0), -int((w.get("publication_date") or "0").replace("-", "") or 0)))
        rows, chosen = [], 0
        for w in works:
            row = {"field": j["field"], "journal": j["journal"], "JIF": j["jif"], "doi": w.get("doi") or "",
                   "title": w.get("title") or "", "openalex_pub_date": w.get("publication_date") or "",
                   "oa_status": w["open_access"].get("oa_status"), "oa_url": w["open_access"].get("oa_url") or "",
                   "citations": w.get("cited_by_count") or 0, "references": w.get("referenced_works_count") or 0,
                   "language": w.get("language") or "",
                   "topic": ((w.get("primary_topic") or {}).get("display_name") or ""),
                   "abstract": abstract(w.get("abstract_inverted_index")), "openalex_id": w["id"]}
            if chosen >= a.per_journal:
                row.update(chosen="no", reason="not in top by citations", earliest_date="")
                rows.append(row)
                continue
            if not w.get("doi"):
                row.update(chosen="no", reason="no DOI (cannot check dates or references)", earliest_date="")
                rows.append(row)
                continue
            try:
                earliest, problems, info = check(w, a.since)
            except Exception as e:  # e.g. Crossref unreachable: do not choose an article we could not check
                row.update(chosen="no", reason=f"check failed: {e}", earliest_date="")
                rows.append(row)
                continue
            row.update(info, earliest_date=earliest)
            if row["language"] and row["language"] != "en":
                problems.append(f"language {row['language']}")
            if problems:
                row.update(chosen="no", reason="; ".join(problems))
            else:
                chosen += 1
                row.update(chosen="yes", reason="OA research article after cutoff", rank=chosen)
            rows.append(row)
        by_field.setdefault(j["field"], []).extend(rows)
        skipped = sum(1 for r in rows if r["chosen"] == "no" and r["reason"] != "not in top by citations")
        report.append((j, sname, len(works), chosen, skipped))
        print(f"{j['field']:16} {j['journal'][:50]:50} OA articles since cutoff: {len(works):4} chosen: {chosen:2} dropped: {skipped}")

    write_excel(by_field, out_dir)
    write_report(report, out_dir, a.since, a.per_journal)


if __name__ == "__main__":
    main()
