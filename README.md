# Do AI Agents Favour Open-Access Articles?

Master's thesis project, Bar-Ilan University.

**Question:** when researchers ask AI tools for literature, do the tools favour open-access articles over paywalled ones?

## Plan

1. **Articles:** 7 fields x 10 top open-access journals x 10 articles from the latest issue = 700 articles.
2. **Prompts:** up to 10 literature-review prompts per article ("Write a paragraph for the literature review about <topic>"), reconstructed from its literature review, each with the papers the authors cited for it.
3. **Tools:** give each prompt to AI and search tools (ChatGPT, Claude, Perplexity, Scopus AI, Google Search, Google Scholar Labs, Web of Science) and collect the articles they return.
4. **Analysis:** compare the returned articles with the papers the authors actually cited, and check the open-access status of each.

## Folders

| Folder | Contents |
|---|---|
| `data/journals/unfiltered-excel/` | JCR exports (2025 JCR, open access, Q1, top 10% by JIF), one Excel file per field |
| `data/journals/filtered-excel/` | Same files with duplicates removed (one row per journal) |
| `data/journals/` | `report.md`, `duplicates.json`, `decisions.json`: how duplicates were resolved |
| `data/articles/candidates-pilot/` | Pilot of article collection on 2 journals |
| `data/articles/candidates/` | Candidate articles: up to 10 OA articles per journal after 1 Aug 2026 (903), with `report.md` |
| `data/articles/selected/` | Final articles: up to 100 most varied per field (659), `selected.xlsx` has them all |
| `data/articles/<field>/` | One folder per article; the PDFs and texts are not pushed to GitHub (see `.gitignore`) |
| `data/articles/dropped/<field>/` | Articles removed on 27 Dec 2026 nearly all because an earlier version was online before the cutoff (reasons in `selected/earlier-versions.csv`). Do not use |
| `data/articles/<field>/<key>/prompts.json` | The article's literature-review prompts with their cited papers |
| `data/answers/` | What each AI tool answered, one file per tool and prompt; `README.md` there has the plan, the tools with their addresses, and the format |
| `docs/model-cutoffs.md` | Tools we test, their models and training cutoffs; why articles start at 1 August 2026 |
| `toolkit/skills/filter-journal/` | Removes duplicate journals and picks the right field for each |
| `toolkit/skills/collect-articles/` | Finds OA research articles after the cutoff, drops preprints, top 10 per journal by citations |
| `toolkit/skills/pick-distinct-articles/` | Chooses up to 100 topic-diverse articles per field (max 15 per journal) |
| `toolkit/skills/extract-review-prompts/` | Writes up to 10 literature-review prompts per article (topic, type, page), with the cited papers (DOI, OA status) as ground truth |
| `toolkit/hooks/` | Loop over all articles (to come) |
| `toolkit/tools/build_results.py` | Turns the saved answers into `data/results/results.xlsx` (questions, articles with their metadata) |
| `toolkit/mcps/` | MCP configs (to come) |
| `.claude/skills/` | Pointers only, so Claude Code finds the skills in `toolkit/` |

## Fields

| Field | JCR file | Rows in file | Journals after filtering |
|---|---|---|---|
| Physics | `physics.xlsx` | 13 | 12 |
| Biology | `biology.xlsx` | 34 | 28 |
| Psychology | `psychology.xlsx` | 14 | 11 |
| Education | `education.xlsx` | 21 | 19 |
| Economics | `economics.xlsx` | 8 | 8 |
| Mathematics | `mathematics.xlsx` | 21 | 18 |
| Computer science | `computer-science.xlsx` | 19 | 12 |

A journal listed under two categories appears twice in a file. Filtering keeps it once, and a journal found in two fields is kept only in the field it fits best (see `data/journals/report.md`).
