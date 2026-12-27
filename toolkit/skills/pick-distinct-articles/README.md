# Pick distinct articles skill

Chooses the final articles per field from the candidates found by `collect-articles`: up to 100 per field, as varied in topic as possible.

## Why

Taking simply the most cited articles can give many papers on the same topic (for example many cancer papers in biology). Similar articles give similar questions, which says less about how the AI tools behave across a field. A varied set covers more of each field.

## How it works

| Step | What |
|---|---|
| 1. Topic fingerprint | Each article becomes a vector of its words: TF-IDF of title, abstract and OpenAlex topic, reduced with SVD (latent semantic analysis). No AI model is downloaded; the result is repeatable. |
| 2. Small fields | If a field has 100 candidates or fewer, all are taken. |
| 3. Topic groups | Otherwise the articles are split into 100 topic groups (k-means). |
| 4. One per group | From each group the most cited article is taken (newer first on ties). |
| 5. Journal limit | At most 15 articles from one journal. A group whose articles all hit the limit is filled with the remaining article least similar to those already chosen. |

Example groups from biology: one group of lactate/lactylation and cancer papers, one of liver cancer papers. One article is taken from each.

## Result (rerun 4 Dec 2026, after dropping 2 repository records in economics)

| Field | Candidates | Selected | Journals | Max from one journal | Topics: selected | Topics: most cited |
|---|---|---|---|---|---|---|
| Biology | 276 | 100 | 27 | 7 | 82 | 75 |
| Computer science | 102 | 100 | 12 | 10 | 65 | 65 |
| Economics | 73 | **73** | 8 | 10 | 51 | 51 |
| Education | 164 | 100 | 18 | 9 | 50 | 43 |
| Mathematics | 110 | 100 | 13 | 10 | 48 | 44 |
| Physics | 108 | 100 | 11 | 10 | 57 | 55 |
| Psychology | 89 | **89** | 11 | 10 | 53 | 53 |
| **Total** | 922 | **662** | | | | |

- Economics and psychology have fewer than 100 candidates, so all were taken.
- Where there was a real choice (biology, education, mathematics), the selection covers more topics than just taking the most cited: biology 82 vs 75, education 50 vs 43, mathematics 48 vs 44.
- "Topics" = number of different OpenAlex topics among the chosen articles. The report also gives the average similarity between them (lower = more varied).

## Update (27 Dec 2026): 113 articles replaced

113 selected articles were dropped, nearly all because of an earlier version before the cutoff (see the `collect-articles` README). The other 549 were kept, and the free places were filled with `--keep`: each with the remaining candidate least similar to those already chosen. Now **659** articles: 100 in biology, education, mathematics and physics, 99 in computer science, 87 in psychology, 73 in economics. Current numbers: `data/articles/selected/report.md`.

Output: `data/articles/selected/` (`<field>.xlsx`, `selected.xlsx`, `report.md`).

## Files

| File | Contents |
|---|---|
| `SKILL.md` | Steps Claude follows |
| `scripts/pick_distinct.py` | The script |

## Run by hand

```
python toolkit/skills/pick-distinct-articles/scripts/pick_distinct.py data/articles/candidates data/articles/selected
```

Options: `--per-field 100`, `--max-per-journal 15`, `--seed 0`. Needs `openpyxl`, `numpy`, `scikit-learn`.
