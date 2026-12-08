---
name: filter-journal
description: Remove duplicate journals from a folder of JCR Excel exports (one file per field). Finds journals listed more than once, decides by reasoning which field each cross-field journal belongs to, and writes filtered Excel files plus a report. Use when the user asks to filter, dedupe or clean journal Excel files.
---

# Filter journal skill

Input: a folder of JCR exports, one `<field>.xlsx` per field (the file name is the field).
Defaults: input `data/journals/unfiltered-excel/`, output `data/journals/filtered-excel/`, work files (`duplicates.json`, `decisions.json`, `report.md`) in `data/journals/`.
The user may give other folders.

Scripts are in `toolkit/skills/filter-journal/scripts/`. They need Python with `openpyxl`.

## Steps

1. **Find duplicates.**
   `python toolkit/skills/filter-journal/scripts/find_duplicates.py <input_dir> <work_dir>`
   This writes `<work_dir>/duplicates.json`. Two kinds:
   - `same-file`: one journal under two JCR categories in the same file. No decision needed; it is merged into one row.
   - `cross-field`: one journal in two or more field files. Needs a decision (step 2).

2. **Decide the field for each cross-field journal (reasoning).**
   For each one, look at:
   - the journal name and publisher,
   - its JCR categories in every file (the `Category` column),
   - its aims and scope (from what you know; if unsure, look at the journal's "Aims and scope" page on the web).
   Pick the one field, among the files it appears in, where its articles mostly belong.
   A category name is strong evidence: a journal whose only category is "PHYSICS, APPLIED" belongs to physics even if it was exported in the biology file.
   If two fields fit equally, prefer the field with fewer journals, so every field can still reach its target count, and say so in the reason.
   Write `<work_dir>/decisions.json`:
   ```json
   {
     "<key from duplicates.json>": {"journal": "...", "field": "physics", "reason": "one short sentence"}
   }
   ```

3. **Write the filtered files.**
   `python toolkit/skills/filter-journal/scripts/write_filtered.py <input_dir> <output_dir> <work_dir>`
   It writes one `<field>.xlsx` per field (same layout as the input, one row per journal) and `<work_dir>/report.md`.
   It stops with an error if a cross-field journal has no decision.

4. **Tell the user** the counts per field and each cross-field decision with its reason, in a short table.
   Flag any field with fewer journals than needed (the study needs 10 per field).
   Do not change the original Excel files.
