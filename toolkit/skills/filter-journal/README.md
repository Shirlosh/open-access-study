# Filter journal skill

Removes duplicate journals from the JCR Excel files, so each journal is counted once and in one field only.

## Why

The JCR exports (one Excel file per field) list some journals more than once:

- **Same file, two categories.** A journal in two JCR categories (for example PSYCHOLOGY and PSYCHOLOGY, CLINICAL) appears twice.
- **Two fields.** A journal appears in two field files (for example a physics journal also exported in the biology file).

If not removed, a journal could be sampled twice, or its articles could be counted in the wrong field.

## How it works

| Step | Who | What |
|---|---|---|
| 1. Find duplicates | script `scripts/find_duplicates.py` | Reads every `<field>.xlsx`. Same journal = same eISSN, else ISSN, else name. Writes `duplicates.json`. |
| 2. Decide the field | Claude (reasoning) | For each journal found in two fields, looks at its name, JCR categories and aims and scope, and picks the field it fits best. Writes `decisions.json` with a one-line reason. |
| 3. Write the files | script `scripts/write_filtered.py` | Writes one filtered `<field>.xlsx` per field (one row per journal) and `report.md`. |

Rules for step 2:
- The JCR category is strong evidence (a journal whose only category is PHYSICS, APPLIED goes to physics).
- If two fields fit equally, choose the field with fewer journals, so every field can reach 10.

Same-file duplicates need no decision: they become one row with both categories joined ("A; B").

## Files

| File | Contents |
|---|---|
| `SKILL.md` | Instructions Claude follows when the skill is called |
| `scripts/find_duplicates.py` | Step 1 |
| `scripts/write_filtered.py` | Step 3 |

Input: `data/journals/unfiltered-excel/`. Output: the filtered Excel files in `data/journals/filtered-excel/`, and `duplicates.json`, `decisions.json`, `report.md` in `data/journals/`.

## How to use

In Claude Code, in this project, ask: *"filter the journal Excel files"* (or name another folder).

Without Claude, run the scripts by hand and write `decisions.json` yourself:

```
python toolkit/skills/filter-journal/scripts/find_duplicates.py data/journals/unfiltered-excel data/journals
python toolkit/skills/filter-journal/scripts/write_filtered.py data/journals/unfiltered-excel data/journals/filtered-excel data/journals
```

Needs Python 3 with `openpyxl` (`pip install openpyxl`).

## Result on the 2025 JCR files (3 Dec 2026)

108 journals, 19 duplicated: 9 in two fields, 10 twice in one file.

| Field | Journals after filtering |
|---|---|
| Physics | 12 |
| Biology | 28 |
| Psychology | 11 |
| Education | 19 |
| Economics | 8 |
| Mathematics | 18 |
| Computer science | 12 |

Decisions with reasons: [`data/journals/report.md`](../../../data/journals/report.md).
