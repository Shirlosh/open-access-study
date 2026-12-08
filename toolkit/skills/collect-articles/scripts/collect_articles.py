"""Collect candidate articles for each journal from OpenAlex (+ Crossref dates).

Usage:
  python collect_articles.py <journals_dir> <out_dir> [--since 2026-08-01] [--per-journal 10]
                             [--issn 2451-9588,1059-0560] [--field psychology]

<journals_dir>: one <field>.xlsx per field (filtered JCR exports).
For each journal it keeps OA research articles first published on or after --since,
drops those with an earlier version (preprint) before --since, ranks by citations
(newer first on ties) and marks the top --per-journal as chosen.

Writes <out_dir>/<field>.xlsx (every article checked, chosen yes/no + reason)
and <out_dir>/report.md (counts per journal).
Without a key OpenAlex gives a small free daily budget shared by everyone on the same network.
For a full run set OPENALEX_API_KEY (free key from https://openalex.org/settings/api).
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
          "referenced_works_count,locations,abstract_inverted_index,primary_topic")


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


def crossref_dates(doi):
    """Earliest Crossref date (DOI registered or online; else print/issue), as YYYY-MM-DD.
    Dates given only as a year are ignored (too vague)."""
    if not doi:
        return (None, ""), ""
    m = get_json(CROSSREF + urllib.parse.quote(doi.replace("https://doi.org/", "")))
    if not m:
        return (None, ""), ""
    m = m["message"]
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


def preprints(work):
    """Return list of (server, date or '') for preprint copies of the work."""
    found = []
    for loc in work.get("locations") or []:
        src = loc.get("source") or {}
        name = src.get("display_name") or ""
        url = loc.get("landing_page_url") or ""
        if loc.get("version") == "publishedVersion" or not (PREPRINT_SERVERS.search(name) or PREPRINT_SERVERS.search(url)):
            continue
        m = re.search(r"arxiv\.org/abs/(\d{2})(\d{2})\.", url)
        d = f"20{m.group(1)}-{m.group(2)}-01" if m else ""
        found.append((name or url, d))
    return found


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
    info = {
        "crossref_first_date": f"{cr_date} ({cr_kind})" if cr_date else "",
        "preprints": "; ".join(f"{s} {d[:7]}".strip() for s, d in pre),
        "openalex_created": created,
    }
    return earliest, problems, info


COLUMNS = ["field", "journal", "JIF", "chosen", "reason", "rank", "doi", "title", "earliest_date",
           "openalex_pub_date", "crossref_first_date", "openalex_created", "oa_status", "oa_url",
           "citations", "references", "preprints", "language", "topic", "abstract", "openalex_id"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("journals_dir")
    ap.add_argument("out_dir")
    ap.add_argument("--since", default="2026-08-01")
    ap.add_argument("--per-journal", type=int, default=10)
    ap.add_argument("--issn", help="comma-separated ISSNs to run only these journals")
    ap.add_argument("--field", help="run only this field")
    a = ap.parse_args()
    load_env()
    print("OpenAlex API key:", "found" if os.environ.get("OPENALEX_API_KEY") else "not set (small shared daily budget)")
    out_dir = Path(a.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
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

    n = a.per_journal
    lines = [f"# Collected articles (cutoff {a.since}, run {date.today().isoformat()})", "",
             f"Up to {n} OA research articles per journal, first published on or after {a.since}, "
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
        flag = " **(fewer than %d)**" % a.per_journal if chosen < a.per_journal else ""
        lines.append(f"| {j['field']} | {j['journal']} | {sname} | {n_} | {skipped} | {chosen}{flag} |")
    (out_dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
