"""Find journals that appear more than once in a folder of JCR Excel exports.

Usage: python find_duplicates.py <input_dir> <work_dir>

Each <field>.xlsx in <input_dir> is one field (the file name is the field).
Writes <work_dir>/duplicates.json and prints a short summary.
A journal is identified by its eISSN, else ISSN, else its name.
"""
import json
import sys
from pathlib import Path

from openpyxl import load_workbook

sys.stdout.reconfigure(encoding="utf-8")


def journal_key(name, issn, eissn):
    for v in (eissn, issn):
        if v and v.strip().upper() not in ("", "N/A"):
            return v.strip().upper()
    return name.strip().upper()


def read_field(path):
    """Return (header, rows). rows: list of dicts with excel_row and all columns."""
    ws = load_workbook(path, read_only=True).active
    header, rows = None, []
    for i, values in enumerate(ws.iter_rows(values_only=True), start=1):
        values = ["" if v is None else str(v).strip() for v in values]
        if header is None:
            if values and values[0] == "Journal name":
                header = values
            continue
        if not values or not values[0]:
            continue
        rec = dict(zip(header, values))
        # data rows have a JIF or a category; footer lines (copyright, terms) do not
        if not rec.get("Category"):
            continue
        rec["excel_row"] = i
        rows.append(rec)
    if header is None:
        raise SystemExit(f"{path.name}: no 'Journal name' header row found")
    return header, rows


def main():
    in_dir, out_dir = Path(sys.argv[1]), Path(sys.argv[2])
    out_dir.mkdir(parents=True, exist_ok=True)
    seen = {}
    for path in sorted(in_dir.glob("*.xlsx")):
        if path.name.startswith("~$"):
            continue
        field = path.stem
        _, rows = read_field(path)
        for r in rows:
            key = journal_key(r["Journal name"], r.get("ISSN", ""), r.get("eISSN", ""))
            j = seen.setdefault(key, {
                "key": key,
                "journal": r["Journal name"],
                "publisher": r.get("Publisher", ""),
                "issn": r.get("ISSN", ""),
                "eissn": r.get("eISSN", ""),
                "jif": next((v for k, v in r.items() if k.endswith("JIF")), ""),
                "entries": [],
            })
            j["entries"].append({"field": field, "file": path.name,
                                 "row": r["excel_row"], "category": r.get("Category", "")})

    dups = []
    for j in seen.values():
        if len(j["entries"]) < 2:
            continue
        j["fields"] = sorted({e["field"] for e in j["entries"]})
        j["categories"] = sorted({e["category"] for e in j["entries"]})
        j["type"] = "cross-field" if len(j["fields"]) > 1 else "same-file"
        dups.append(j)

    (out_dir / "duplicates.json").write_text(json.dumps(dups, indent=2, ensure_ascii=False), encoding="utf-8")
    cross = [d for d in dups if d["type"] == "cross-field"]
    print(f"journals: {len(seen)} | duplicated: {len(dups)} "
          f"(cross-field: {len(cross)}, same-file: {len(dups) - len(cross)})")
    for d in cross:
        where = ", ".join(f"{e['field']} row {e['row']} [{e['category']}]" for e in d["entries"])
        print(f"  NEEDS DECISION  {d['journal']} ({d['key']}): {where}")


if __name__ == "__main__":
    main()
