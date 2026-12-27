---
name: collect-articles
description: Build the candidate article list for each journal. Uses OpenAlex and Crossref to find open-access research articles first published on or after the cutoff date (default 1 Aug 2026), drops articles with an earlier version (preprint), ranks by citations and marks the top 10 per journal. Use when the user asks to collect, find or list articles from the journals.
---

# Collect articles

Script: `toolkit/skills/collect-articles/scripts/collect_articles.py` (Python with `openpyxl`, internet access).

## Steps

1. **Confirm the inputs with the user** if not given:
   - journals folder (default `data/journals/filtered-excel/`),
   - cutoff date (default `2026-08-01`, see `docs/model-cutoffs.md`),
   - which journals: all, one field (`--field psychology`) or some ISSNs (`--issn 2451-9588,1059-0560`).
   For a first try on new data, run 2 journals only.

2. **Run:**
   ```
   python toolkit/skills/collect-articles/scripts/collect_articles.py data/journals/filtered-excel data/articles/candidates [--since 2026-08-01] [--per-journal 10] [--field F] [--issn A,B]
   ```
   For all journals the OpenAlex key must be set: the user writes it in `.env` at the project root (`OPENALEX_API_KEY=...`; template in `.env.example`), or sets the environment variable. The script reads `.env` itself. Free key: https://openalex.org/settings/api. Without a key OpenAlex allows only a small daily budget shared by the whole network. Never create the key for the user.

3. **What the script does per journal:**
   - finds the journal in OpenAlex by eISSN/ISSN;
   - gets all research articles (`type: article`, so no reviews or editorials) that are open access, published on or after the cutoff;
   - ranks them by citations, newer first on ties;
   - goes down the list and checks each one until 10 pass:
     - earliest date = earliest of OpenAlex publication date and Crossref DOI-registered / online date (print or issue dates only if those are missing, because they can be a whole-year volume date); an OpenAlex date of YYYY-01-01 means "year only" and is ignored; must be on or after the cutoff;
     - no earlier version before the cutoff: every other copy OpenAlex lists and every preprint the publisher linked in Crossref is dated (arXiv, bioRxiv, medRxiv, PsyArXiv, SSRN, ChemRxiv, Research Square, HAL, Zenodo, OSF, ...), and Crossref is searched for a preprint with the same title and an author in common. Data, code and study registrations do not count. A copy whose date cannot be found also drops the article ("date unknown");
     - OpenAlex did not have a record before the cutoff (a sign of an earlier version, such as a working paper);
     - a real journal article: Crossref type `journal-article`; if not in Crossref, the DOI must not be a DataCite (repository) DOI; language is English.

4. **Check the output** in `<out_dir>/`:
   - `<field>.xlsx`: every article checked, with `chosen` yes/no and `reason`, dates, OA status and link, citations, references count, preprints, topic, abstract;
   - `report.md`: per journal, how many OA articles since the cutoff, how many dropped, how many chosen. Journals with fewer than 10 are marked.

5. **After pick-distinct-articles, check the titles of the selection** (costs $0.001 of OpenAlex budget per article, never twice for the same one):
   ```
   python toolkit/skills/collect-articles/scripts/collect_articles.py data/journals/filtered-excel data/articles/candidates --check-titles data/articles/selected/selected.xlsx
   ```
   If it drops any, run pick-distinct-articles with `--keep` and this check again, until it drops none.

6. **To check an existing list again** without collecting anew: `--recheck` (slow, about 90 minutes for all journals, free). It drops what fails and gives the place to the journal's next most cited article. `--recheck --unsure` repeats only the journals with a failed check or an unknown date.

7. **Tell the user the counts per journal, the journals with fewer than 10, and the common reasons for dropping. Point out anything odd (for example a journal with 0 articles, or all articles marked gold in a journal known to be hybrid: check with `group_by=open_access.oa_status` in OpenAlex).
