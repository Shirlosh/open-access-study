"""Pick the most distinct (topic-diverse) articles per field from the collect-articles output.

Usage:
  python pick_distinct.py <candidates_dir> <out_dir> [--per-field 100] [--max-per-journal 15] [--seed 0] [--keep]

<candidates_dir>: one <field>.xlsx per field from collect-articles (uses rows with chosen = yes).

Method, per field:
1. Topic fingerprint of each article: TF-IDF of title + abstract + OpenAlex topic,
   reduced with SVD (LSA) and normalised.
2. If the pool has no more than --per-field articles, all are taken.
3. Otherwise cluster into --per-field groups (k-means) and from each group take the
   most cited article (newer first on ties) whose journal is still under --max-per-journal.
4. Groups whose articles are all blocked by the journal limit are filled with the
   remaining article farthest from everything already picked.

--keep: keep the articles already selected in <out_dir> that are still candidates, and fill only the
free places, each with the remaining article farthest from everything already picked (as in 4).

Writes <out_dir>/<field>.xlsx (every candidate, selected yes/no, cluster, reason),
<out_dir>/selected.xlsx (all selected articles, all fields) and <out_dir>/report.md.
"""
import argparse
import sys
from collections import Counter
from datetime import date
from pathlib import Path

import numpy as np
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font
from sklearn.cluster import KMeans
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

sys.stdout.reconfigure(encoding="utf-8")


def read_candidates(path):
    rows = list(load_workbook(path, read_only=True).active.iter_rows(values_only=True))
    header = list(rows[0])
    return header, [dict(zip(header, r)) for r in rows[1:] if r and r[header.index("chosen")] == "yes"]


def fingerprints(arts, seed):
    texts = [" ".join(str(a.get(k) or "") for k in ("title", "title", "abstract", "topic")) for a in arts]
    tfidf = TfidfVectorizer(stop_words="english", sublinear_tf=True, min_df=1, max_df=0.5,
                            ngram_range=(1, 2), token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z-]+\b").fit_transform(texts)
    dims = max(2, min(100, tfidf.shape[0] - 1, tfidf.shape[1] - 1))
    x = TruncatedSVD(n_components=dims, random_state=seed).fit_transform(tfidf)
    return normalize(x)


def popularity_key(a):
    """Most cited first; on ties, newer first."""
    newer = int(str(a.get("earliest_date") or "0").replace("-", "") or 0)
    return (-(a.get("citations") or 0), -newer)


def mean_similarity(x, idx):
    if len(idx) < 2:
        return float("nan")
    s = x[idx] @ x[idx].T
    n = len(idx)
    return float((s.sum() - n) / (n * (n - 1)))


def farthest(arts, x, chosen, per_journal, cap):
    """The article least similar to all those already chosen, from a journal still under the limit."""
    rest = [i for i in range(len(arts)) if i not in chosen and per_journal[arts[i]["journal"]] < cap]
    if not rest:
        return None
    return rest[int(np.argmin((x[rest] @ x[chosen].T).max(axis=1)))]


def keep_and_fill(arts, x, k, cap, path):
    """Keep the earlier selection where still possible and fill the free places."""
    rows = list(load_workbook(path, read_only=True).active.iter_rows(values_only=True))
    old = {r["doi"]: r for r in (dict(zip(rows[0], r)) for r in rows[1:])}
    labels = [old.get(a["doi"], {}).get("topic_group", "") for a in arts]
    chosen = [i for i, a in enumerate(arts) if old.get(a["doi"], {}).get("selected") == "yes"]
    reason = {i: old[arts[i]["doi"]]["selection_reason"] for i in chosen}
    per_journal = Counter(arts[i]["journal"] for i in chosen)
    while len(chosen) < k:
        best = farthest(arts, x, chosen, per_journal, cap)
        if best is None:
            break
        chosen.append(best)
        per_journal[arts[best]["journal"]] += 1
        reason[best] = "replacement for a dropped article: farthest remaining article"
    return chosen, labels, reason


def pick(arts, x, k, cap, seed):
    n = len(arts)
    if n <= k:
        return list(range(n)), [0] * n, {i: "pool not larger than target: all taken" for i in range(n)}
    labels = KMeans(n_clusters=k, n_init=10, random_state=seed).fit_predict(x)
    per_journal, chosen, reason = Counter(), [], {}
    order = sorted(range(n), key=lambda i: popularity_key(arts[i]))
    empty = []
    for c in range(k):
        members = [i for i in order if labels[i] == c]
        ok = next((i for i in members if per_journal[arts[i]["journal"]] < cap), None)
        if ok is None:
            empty.append(c)
            continue
        chosen.append(ok)
        per_journal[arts[ok]["journal"]] += 1
        reason[ok] = f"most cited in topic group {c} ({len(members)} articles)"
    for c in empty:
        best = farthest(arts, x, chosen, per_journal, cap)
        if best is None:
            break
        chosen.append(best)
        per_journal[arts[best]["journal"]] += 1
        reason[best] = f"topic group {c} full by journal limit: farthest remaining article"
    return chosen, labels, reason


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("candidates_dir")
    ap.add_argument("out_dir")
    ap.add_argument("--per-field", type=int, default=100)
    ap.add_argument("--max-per-journal", type=int, default=15)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--keep", action="store_true", help="keep the earlier selection, fill only the free places")
    a = ap.parse_args()
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    cols = ["field", "journal", "selected", "selection_reason", "topic_group", "citations", "earliest_date",
            "doi", "title", "topic", "oa_status", "oa_url", "references", "preprints", "abstract", "openalex_id"]
    all_selected, summary = [], []
    for path in sorted(Path(a.candidates_dir).glob("*.xlsx")):
        if path.name.startswith("~$"):
            continue
        field = path.stem
        _, arts = read_candidates(path)
        if not arts:
            continue
        x = fingerprints(arts, a.seed)
        if a.keep and (out / f"{field}.xlsx").exists():
            chosen, labels, reason = keep_and_fill(arts, x, a.per_field, a.max_per_journal, out / f"{field}.xlsx")
        else:
            chosen, labels, reason = pick(arts, x, a.per_field, a.max_per_journal, a.seed)
        chosen_set = set(chosen)

        # how distinct: mean cosine similarity of the selection vs. simply the most cited
        top_cited = sorted(range(len(arts)), key=lambda i: popularity_key(arts[i]))[:len(chosen)]
        sim_sel, sim_top, sim_all = (mean_similarity(x, chosen), mean_similarity(x, top_cited),
                                     mean_similarity(x, list(range(len(arts)))))
        journals = Counter(arts[i]["journal"] for i in chosen)
        topics = lambda idx: len({arts[i].get("topic") for i in idx if arts[i].get("topic")})
        summary.append((field, len(arts), len(chosen), len(journals), max(journals.values()),
                        topics(chosen), topics(top_cited), sim_sel, sim_top))
        print(f"{field:16} pool {len(arts):4}  selected {len(chosen):3}  journals {len(journals):2}  "
              f"max/journal {max(journals.values()):2}  topics {topics(chosen)} vs top-cited {topics(top_cited)}  "
              f"similarity {sim_sel:.3f} vs {sim_top:.3f}")

        wb = Workbook()
        ws = wb.active
        ws.title = field[:31]
        ws.append(cols)
        for c in ws[1]:
            c.font = Font(bold=True)
        for i, art in enumerate(arts):
            row = dict(art, field=field, selected="yes" if i in chosen_set else "no",
                       selection_reason=reason.get(i, "another article in its topic group was more cited"),
                       topic_group=int(labels[i]) if labels[i] not in ("", None) else "")
            ws.append([row.get(c, "") for c in cols])
            if i in chosen_set:
                all_selected.append(row)
        ws.freeze_panes = "A2"
        wb.save(out / f"{field}.xlsx")

    wb = Workbook()
    ws = wb.active
    ws.title = "selected"
    ws.append(cols)
    for c in ws[1]:
        c.font = Font(bold=True)
    for r in all_selected:
        ws.append([r.get(c, "") for c in cols])
    ws.freeze_panes = "A2"
    wb.save(out / "selected.xlsx")

    lines = [f"# Distinct articles per field (run {date.today().isoformat()})", "",
             f"Target {a.per_field} per field, at most {a.max_per_journal} per journal. "
             "Topic fingerprint: TF-IDF of title, abstract and OpenAlex topic (LSA). "
             "Clusters by k-means; the most cited article of each cluster is taken.", "",
             "How varied: number of different OpenAlex topics among the chosen articles (higher = more varied), "
             "and average similarity between them (lower = more varied). "
             "'Top cited' = simply taking the same number of most cited articles, for comparison.", "",
             "| Field | Candidates | Selected | Journals | Max from one journal | Topics: selected | Topics: top cited | Similarity: selected | Similarity: top cited |",
             "|---|---|---|---|---|---|---|---|---|"]
    for f, n, s_, j, m, ts, tt, ss, st in summary:
        lines.append(f"| {f} | {n} | {s_} | {j} | {m} | {ts} | {tt} | {ss:.3f} | {st:.3f} |")
    lines.append(f"| **total** | {sum(r[1] for r in summary)} | {sum(r[2] for r in summary)} | | | | | | |")
    short = [r for r in summary if r[2] < a.per_field]
    if short:
        lines += ["", f"Fields with fewer than {a.per_field} (all candidates taken): " +
                  ", ".join(f"{r[0]} ({r[2]})" for r in short) + "."]
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
