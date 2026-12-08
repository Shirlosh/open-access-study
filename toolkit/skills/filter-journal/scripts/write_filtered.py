"""Write filtered copies of the JCR Excel files, one row per journal.

Usage: python write_filtered.py <input_dir> <output_dir> [work_dir]

work_dir holds duplicates.json, decisions.json and report.md (default: output_dir).

Needs <work_dir>/duplicates.json (from find_duplicates.py) and
<work_dir>/decisions.json: {"<key>": {"journal": ..., "field": ..., "reason": ...}}
with one decision for every cross-field duplicate.

- Same-file duplicates: kept once; their categories are joined with "; ".
- Cross-field duplicates: kept only in the decided field.
Writes <output_dir>/<field>.xlsx and <work_dir>/report.md.
"""
import json
import sys
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).parent))
from find_duplicates import journal_key  # noqa: E402


def main():
    in_dir, out_dir = Path(sys.argv[1]), Path(sys.argv[2])
    work = Path(sys.argv[3]) if len(sys.argv) > 3 else out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    dups = json.loads((work / "duplicates.json").read_text(encoding="utf-8"))
    decisions = json.loads((work / "decisions.json").read_text(encoding="utf-8"))
    dup_by_key = {d["key"]: d for d in dups}

    missing = [d["journal"] for d in dups if d["type"] == "cross-field" and d["key"] not in decisions]
    bad = [k for k, v in decisions.items() if k in dup_by_key and v["field"] not in dup_by_key[k]["fields"]]
    if missing or bad:
        raise SystemExit(f"missing decisions: {missing}; decided field not among the journal's fields: {bad}")

    counts = {}
    for path in sorted(in_dir.glob("*.xlsx")):
        if path.name.startswith("~$"):
            continue
        field = path.stem
        src = load_workbook(path, read_only=True).active
        all_rows = [["" if v is None else v for v in r] for r in src.iter_rows(values_only=True)]
        h = next(i for i, r in enumerate(all_rows) if r and str(r[0]).strip() == "Journal name")
        header = [str(v).strip() for v in all_rows[h]]
        col = {name: i for i, name in enumerate(header)}

        kept, order, footer = {}, [], []
        for r in all_rows[h + 1:]:
            if not r or not str(r[0]).strip():
                continue
            if not str(r[col["Category"]]).strip():
                footer.append(r)  # copyright / terms lines
                continue
            key = journal_key(str(r[col["Journal name"]]), str(r[col["ISSN"]]), str(r[col["eISSN"]]))
            if key in decisions and decisions[key]["field"] != field:
                continue  # belongs to another field
            if key in kept:
                cats = kept[key][col["Category"]].split("; ")
                if r[col["Category"]] not in cats:
                    kept[key][col["Category"]] += "; " + r[col["Category"]]
                continue
            kept[key] = list(r)
            order.append(key)

        wb = Workbook()
        ws = wb.active
        ws.title = field[:31]
        for r in all_rows[:h]:
            ws.append(r)
        ws.append(header)
        for c in ws[ws.max_row]:
            c.font = Font(bold=True)
        for key in order:
            ws.append(kept[key])
        ws.append([])
        for r in footer:
            ws.append(r)
        wb.save(out_dir / f"{field}.xlsx")
        counts[field] = len(order)

    lines = ["# Duplicate journals: decisions", "",
             "Same journal = same eISSN (else ISSN, else name).", "",
             "## Journals per field after filtering", "", "| Field | Journals |", "|---|---|"]
    lines += [f"| {f} | {n} |" for f, n in counts.items()]
    lines += ["", "## Journal in two or more fields (decided by reasoning)", "",
              "| Journal | Found in | Kept in | Reason |", "|---|---|---|---|"]
    for d in dups:
        if d["type"] == "cross-field":
            dec = decisions[d["key"]]
            found = "; ".join(f"{e['field']} row {e['row']} ({e['category']})" for e in d["entries"])
            lines.append(f"| {d['journal']} | {found} | **{dec['field']}** | {dec['reason']} |")
    lines += ["", "## Same journal twice in one file (merged into one row)", "",
              "| Journal | File | Rows | Categories |", "|---|---|---|---|"]
    for d in dups:
        if d["type"] == "same-file":
            rows = ", ".join(str(e["row"]) for e in d["entries"])
            lines.append(f"| {d['journal']} | {d['entries'][0]['file']} | {rows} | {'; '.join(d['categories'])} |")
    (work / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("journals per field:", counts)


if __name__ == "__main__":
    main()
