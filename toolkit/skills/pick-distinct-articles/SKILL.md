---
name: pick-distinct-articles
description: Choose the final articles per field from the collect-articles candidates, picking the most topic-diverse set (default 100 per field, at most 15 per journal). Groups articles by topic (TF-IDF of title, abstract, topic + k-means) and takes the most cited article in each group. Use when the user asks to pick, select or choose the final or most distinct articles.
---

# Pick distinct articles

Script: `toolkit/skills/pick-distinct-articles/scripts/pick_distinct.py` (Python with `openpyxl`, `numpy`, `scikit-learn`). No internet needed.

## Steps

1. **Inputs** (ask only if the user wants to change them):
   - candidates folder from collect-articles (default `data/articles/candidates/`, rows with `chosen = yes`),
   - target per field (default 100), limit per journal (default 15), random seed (default 0, keeps the result repeatable).

2. **Run:**
   ```
   python toolkit/skills/pick-distinct-articles/scripts/pick_distinct.py data/articles/candidates data/articles/selected [--per-field 100] [--max-per-journal 15] [--seed 0] [--keep]
   ```

   `--keep`: after articles were dropped from the candidates, keep the rest of the earlier selection and fill only the free places, each with the remaining article least similar to those already chosen.

3. **What it does per field:**
   - makes a topic fingerprint of each article: TF-IDF of title (counted twice), abstract and OpenAlex topic, reduced with SVD;
   - if the field has no more candidates than the target, takes them all;
   - otherwise splits the articles into as many topic groups as the target (k-means) and takes the most cited article of each group (newer first on ties), skipping journals that reached the limit;
   - a group left empty by the journal limit is filled with the remaining article least similar to those already chosen.

4. **Check the output** in `data/articles/selected/`:
   - `<field>.xlsx`: every candidate with `selected` yes/no, `selection_reason` and `topic_group`;
   - `selected.xlsx`: all selected articles of all fields in one sheet (input for the next steps);
   - `report.md`: per field the counts, journals, and how varied the choice is (number of OpenAlex topics, average similarity) compared with simply taking the most cited.

5. **Tell the user** the counts per field, fields under the target, and whether the selection is more varied than the most cited (more topics, lower similarity). Look at 2 or 3 topic groups in one field to confirm they make sense.
