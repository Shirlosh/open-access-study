# Distinct articles per field (run 2026-12-27)

Target 100 per field, at most 15 per journal. Topic fingerprint: TF-IDF of title, abstract and OpenAlex topic (LSA). Clusters by k-means; the most cited article of each cluster is taken.

How varied: number of different OpenAlex topics among the chosen articles (higher = more varied), and average similarity between them (lower = more varied). 'Top cited' = simply taking the same number of most cited articles, for comparison.

| Field | Candidates | Selected | Journals | Max from one journal | Topics: selected | Topics: top cited | Similarity: selected | Similarity: top cited |
|---|---|---|---|---|---|---|---|---|
| biology | 274 | 100 | 27 | 5 | 88 | 83 | 0.023 | 0.031 |
| computer-science | 99 | 99 | 12 | 10 | 66 | 66 | 0.012 | 0.012 |
| economics | 73 | 73 | 8 | 10 | 49 | 49 | 0.019 | 0.019 |
| education | 164 | 100 | 18 | 9 | 52 | 43 | 0.027 | 0.033 |
| mathematics | 107 | 100 | 13 | 10 | 49 | 46 | 0.015 | 0.017 |
| physics | 103 | 100 | 11 | 10 | 58 | 57 | 0.012 | 0.013 |
| psychology | 87 | 87 | 11 | 10 | 50 | 50 | 0.016 | 0.016 |
| **total** | 907 | 659 | | | | | | |

Fields with fewer than 100 (all candidates taken): computer-science (99), economics (73), psychology (87).
