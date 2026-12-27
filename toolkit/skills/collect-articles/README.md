# Collect articles skill

Builds the list of candidate articles for each journal: open-access research articles that no tested AI model could have seen in training. Nothing is downloaded yet, and the final 700 are not chosen here (that is the next skill, `pick-distinct-articles`).

## Rules

| Rule | Why |
|---|---|
| First published on or after **1 August 2026** | The latest training cutoff of the tested models is June 2026; one extra month as a margin (see `docs/model-cutoffs.md`). |
| **Earliest** date counts (OpenAlex publication date or Crossref DOI-registered / online date) | An article is "out" from the first day anyone could see it. Print and issue dates are used only when nothing else exists, because some journals put every article of the year under one January volume date. OpenAlex dates of YYYY-01-01 mean "year only" and are ignored. |
| **No earlier version before the cutoff** (preprint on any server, working paper, conference version, or an older OpenAlex record) | A model may have learned the preprint. |
| **Research articles only** (no reviews, editorials, corrections) | We need a literature review plus original work. |
| **Open access**, checked per article | Hybrid journals are fine if the article itself is OA. |
| English | Questions and tools are in English. |
| A real journal article: Crossref type `journal-article`; not a DataCite DOI | OpenAlex sometimes files repository records (e.g. Zenodo, DataCite DOIs) under a journal. DOIs from other journal registries (e.g. Airiti for Educational Technology & Society) are kept. |
| **Top 10 per journal by citations** (newer first on ties) | "Most popular". Citations are low for new articles (0 to 35 in the pilot), so this is a weak signal; the counts are saved. |

## Data sources

- **OpenAlex** (openalex.org): free open catalogue of research papers. Gives the article list per journal, type, OA status, citations, preprint copies, abstract and topic.
- **Crossref** (crossref.org): the official DOI registry, filled by the publishers. Gives the date each DOI was registered and the online/print dates.

## Pilot (3 Dec 2026): 2 journals

| Journal | OA research articles since 1 Aug | Dropped | Chosen |
|---|---|---|---|
| Computers in Human Behavior Reports (psychology) | 237 | 10 (4 arXiv preprints from 2025, 6 older records) | 10 |
| International Review of Economics & Finance (economics) | 465 | 5 (2 arXiv preprints, 3 older records) | 10 |

Checks done:
- **Counts vs Crossref:** DOIs registered since 1 Aug: Crossref 262 / OpenAlex 259 (psychology), 481 / 469 (economics). OpenAlex is only a few days behind.
- **OA status:** International Review of Economics & Finance was hybrid in 2024 (452 closed articles) but every 2026 article has a CC licence and the journal is now in DOAJ, so "gold" is correct.
- **Lesson:** among the most cited new articles, many (about 1 in 3 in psychology) had an earlier version. Without this check they would have been chosen.

## Full run (3 Dec 2026): all 108 journals

Results: `data/articles/candidates/` (one Excel file per field, plus `report.md`).

| Field | Journals | With 10 | Fewer | None | Articles |
|---|---|---|---|---|---|
| Biology | 28 | 26 | 2 | 0 | 276 |
| Computer science | 12 | 8 | 4 | 0 | 102 |
| Economics | 8 | 6 | 2 | 0 | 73 |
| Education | 19 | 15 | 3 | 1 | 164 |
| Mathematics | 18 | 8 | 5 | 5 | 110 |
| Physics | 12 | 10 | 1 | 1 | 108 |
| Psychology | 11 | 7 | 4 | 0 | 89 |
| **Total** | 108 | 80 | 21 | 7 | **922** |

- Journals with fewer than 10 give what they have; nothing is added from elsewhere.
- Dropped among the checked articles: 432 had a preprint before the cutoff, 132 had an older OpenAlex record, 126 were online before the cutoff, 3 had no DOI, 1 was in French.
- Mathematics and physics lose the most to preprints (arXiv), for example PRX Quantum (125 of 133 dropped) and Journal of the European Mathematical Society (30 of 30).
- OA status of the chosen: 741 gold, 179 diamond, 2 bronze, 1 green, 1 hybrid.
- Citations of the chosen: median 1, maximum 16, and 400 have 0. At this age "most popular" barely separates articles.
- Fixed after the question pilot (4 Dec): 2 Zenodo records filed under Oeconomia Copernicana (one was a business plan) are now dropped as DataCite repository records; economics 75 -> 73.
- Fixed during the run: some journals (e.g. Journal of Function Spaces) are dated only by year in OpenAlex and by volume (January) in Crossref, so their new articles were first missed. The date rule above handles this.

## Second check (27 Dec 2026): earlier versions that were missed

A selected mathematics article turned out to be on arXiv since 2022. The first run could date only arXiv copies: preprints on bioRxiv, PsyArXiv, SSRN and others were listed without a date and let through, and some preprints were not in the OpenAlex record at all. The check now dates every copy, uses the preprint links in Crossref, and searches by title and author (rules in `SKILL.md`).

All 922 candidates were checked again with `--recheck`, then the titles of the selection with `--check-titles`:

| Field | Candidates before | Candidates now | Selected articles dropped |
|---|---|---|---|
| Biology | 276 | 274 | 47 |
| Computer science | 102 | 99 | 20 |
| Economics | 73 | 73 | 3 |
| Education | 164 | 164 | 4 |
| Mathematics | 110 | 104 | 8 |
| Physics | 108 | 102 | 15 |
| Psychology | 89 | 87 | 16 |
| **Total** | 922 | **903** | **113 of 662** |

- A dropped article's place went to the next most cited article of the same journal, from the list of 3 Dec 2026.
- The dropped articles and the reason for each: `data/articles/selected/earlier-versions.csv`.
- 4 of the 113 were dropped by hand: two EMS Surveys articles (a copy on the author's website before the cutoff, and a subscription is needed until they are in an issue), one closed article (its "free" repository copy has no file) and one accepted but not yet published article.
- **Limit:** authors' personal websites are not checked, and a preprint under a clearly different title that nobody linked to the article can still be missed.

## Files

| File | Contents |
|---|---|
| `SKILL.md` | Steps Claude follows |
| `scripts/collect_articles.py` | The script |

## Run by hand

```
python toolkit/skills/collect-articles/scripts/collect_articles.py data/journals/filtered-excel data/articles/candidates
```

Options: `--since 2026-08-01`, `--per-journal 10`, `--field psychology`, `--issn 2451-9588,1059-0560`.
For a full run, write your OpenAlex key in `.env` at the project root (`OPENALEX_API_KEY=...`, template in `.env.example`). The script reads it itself; `.env` is not pushed to GitHub. Free key: https://openalex.org/settings/api. Without a key OpenAlex gives only a small daily budget shared by the network.
