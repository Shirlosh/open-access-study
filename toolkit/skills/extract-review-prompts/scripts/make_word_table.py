import json, sys, pathlib
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.shared import Cm, Pt, RGBColor
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

res = pathlib.Path(sys.argv[1])
out = pathlib.Path(sys.argv[2])
order = ["biology", "physics", "education", "economics"]
items = []
for f in sorted(res.rglob("*.json")):
    d = json.loads(f.read_text(encoding="utf-8"))
    items.append(d)
items.sort(key=lambda d: order.index(d["article"]["field"]) if d["article"]["field"] in order else 99)

doc = Document()
sec = doc.sections[0]
sec.orientation = WD_ORIENT.LANDSCAPE
sec.page_width, sec.page_height = sec.page_height, sec.page_width
for m in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
    setattr(sec, m, Cm(1.5))
st = doc.styles["Normal"]
st.font.name = "Calibri"
st.font.size = Pt(10)

doc.add_heading("Pilot v2: literature-review prompts (extract-review-prompts)", level=1)
nq = sum(len(d.get("prompts", [])) for d in items if d.get("status") == "ok")
gts = [g for d in items if d.get("status") == "ok" for q in d["prompts"] for g in q["ground_truth"]]
noa = sum(1 for g in gts if g.get("is_oa"))
doc.add_paragraph(
    f"Pilot run of 8 Dec 2026 on 4 articles. Each prompt is: Write a paragraph for the literature review about <topic>. {nq} prompts, {len(gts)} cited papers, "
    f"{noa} open access ({round(100*noa/len(gts))}%). Cited (OA) = number of papers the authors cited "
    f"for that part of the literature review (the ground truth), and how many of them are open access.")

def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    s = OxmlElement("w:shd")
    s.set(qn("w:val"), "clear"); s.set(qn("w:color"), "auto"); s.set(qn("w:fill"), hexcolor)
    tcPr.append(s)

def repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    h = OxmlElement("w:tblHeader"); h.set(qn("w:val"), "true"); trPr.append(h)

widths = [Cm(2.0), Cm(6.5), Cm(0.8), Cm(11.0), Cm(2.3), Cm(1.4), Cm(1.9)]
t = doc.add_table(rows=1, cols=7)
t.style = "Table Grid"
hdr = ["Field", "Article", "#", "Topic", "Type", "Page", "Cited (OA)"]
for i, h in enumerate(hdr):
    c = t.rows[0].cells[i]
    c.text = ""
    r = c.paragraphs[0].add_run(h); r.bold = True
    shade(c, "D9E2F3")
repeat_header(t.rows[0])

def add_link(par, url, text):
    rid = par.part.relate_to(url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink", is_external=True)
    h = OxmlElement("w:hyperlink"); h.set(qn("r:id"), rid)
    r = OxmlElement("w:r"); rPr = OxmlElement("w:rPr")
    st = OxmlElement("w:rStyle"); st.set(qn("w:val"), "Hyperlink"); rPr.append(st)
    col = OxmlElement("w:color"); col.set(qn("w:val"), "0563C1"); rPr.append(col)
    u = OxmlElement("w:u"); u.set(qn("w:val"), "single"); rPr.append(u)
    sz = OxmlElement("w:sz"); sz.set(qn("w:val"), "18"); rPr.append(sz)
    r.append(rPr); t_ = OxmlElement("w:t"); t_.text = text; r.append(t_); h.append(r)
    par._p.append(h)

def short(g):
    title = (g.get("title") or g.get("reference") or "").strip().rstrip(".")
    lab = g.get("label") or ""
    oa = g.get("oa_status") or ("open" if g.get("is_oa") else "closed")
    return lab, title, oa, bool(g.get("is_oa"))

for d in items:
    a = d["article"]
    field = a["field"].capitalize()
    art = f'{a["title"]}\n{a["journal"]}, {a["publication_date"]}'
    url = f'https://doi.org/{a["doi"]}'
    if d.get("status") != "ok":
        row = t.add_row()
        vals = [field, art, "", f'Excluded: {d.get("exclude_reason", "")}', "", "", ""]
        for i, v in enumerate(vals):
            row.cells[i].text = v
        add_link(row.cells[1].add_paragraph(), url, url)
        continue
    first = None
    for q in d["prompts"]:
        row = t.add_row()
        if first is None:
            first = row
            row.cells[0].text = field
            row.cells[1].text = art
        gt = q["ground_truth"]
        k = sum(1 for g in gt if g.get("is_oa"))
        row.cells[2].text = str(q["n"])
        row.cells[3].text = q["topic"]
        row.cells[4].text = q.get("type", "")
        row.cells[5].text = str(q.get("page") or "")
        row.cells[6].text = f"{len(gt)} ({k})"
    last = t.rows[-1]
    if first is not last:
        for col in (0, 1):
            top = first.cells[col]
            merged = top.merge(last.cells[col])
            txt = field if col == 0 else art
            for p in merged.paragraphs[1:]:
                p._element.getparent().remove(p._element)
            merged.paragraphs[0].text = txt
            if col == 1:
                add_link(merged.add_paragraph(), url, url)

for row in t.rows:
    for i, w in enumerate(widths):
        row.cells[i].width = w
        for p in row.cells[i].paragraphs:
            for r in p.runs:
                r.font.size = Pt(9)

doc.save(out)
print("saved", out, "prompts", nq)
