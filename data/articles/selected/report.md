# Distinct articles per field (run 2026-12-04)

Target 100 per field, at most 15 per journal. Topic fingerprint: TF-IDF of title, abstract and OpenAlex topic (LSA). Clusters by k-means; the most cited article of each cluster is taken.

How varied: number of different OpenAlex topics among the chosen articles (higher = more varied), and average similarity between them (lower = more varied). 'Top cited' = simply taking the same number of most cited articles, for comparison.

| Field | Candidates | Selected | Journals | Max from one journal | Topics: selected | Topics: top cited | Similarity: selected | Similarity: top cited |
|---|---|---|---|---|---|---|---|---|
| biology | 276 | 100 | 27 | 7 | 82 | 75 | 0.027 | 0.034 |
| computer-science | 102 | 100 | 12 | 10 | 65 | 65 | 0.012 | 0.012 |
| economics | 73 | 73 | 8 | 10 | 51 | 51 | 0.019 | 0.019 |
| education | 164 | 100 | 18 | 9 | 50 | 43 | 0.028 | 0.033 |
| mathematics | 110 | 100 | 13 | 10 | 48 | 44 | 0.015 | 0.018 |
| physics | 108 | 100 | 11 | 10 | 57 | 55 | 0.013 | 0.014 |
| psychology | 89 | 89 | 11 | 10 | 53 | 53 | 0.016 | 0.016 |
| **total** | 922 | 662 | | | | | | |

Fields with fewer than 100 (all candidates taken): economics (73), psychology (89).
