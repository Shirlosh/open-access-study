# Pilot test v1: research questions (4 Dec 2026)

First version of the skill (then called `extract-research-questions`): 5 long questions per article. Replaced on 8 Dec 2026 by short literature-review prompts, see `../README.md`.

The skill was run on the 4 articles whose full text could be downloaded automatically (the first selected article in biology, physics, education and economics). Each article was done by a separate Claude agent that got only `SKILL.md`, to test whether the instructions work on their own.

Results: `results/<field>/<key>.json`. Drafts: `data/articles/<field>/<key>/questions.draft.json`.

## Outcome

| Field | Article | Full text | Result | Questions | Cited papers (OA) |
|---|---|---|---|---|---|
| Biology | Glycolytic enolase 1-induced H4K12 lactylation activates quiescent breast cancer stem-like cells (Signal Transduction and Targeted Therapy) | XML | passed first run | 5 | 26 (18) |
| Physics | Spectrally partitioned all-optical memristors for highly linear neuromorphic vision (Nano-Micro Letters) | XML | passed first run | 5 | 29 (14) |
| Education | Guarded adoption of generative AI in higher education (Int. J. of Educational Technology in Higher Education) | PDF | passed first run | 5 | 20 (14) |
| Economics | Business policy analysis for "Online Basket" (filed under Oeconomia Copernicana) | PDF | **excluded** | 0 | - |

Total: 15 questions, 75 cited papers, 46 OA (61%). Every cited paper got a DOI; none unresolved.

## The questions

### Biology (Introduction only)
| # | Question | Cited (OA) |
|---|---|---|
| 1 | Do dormant or slow-cycling tumour-initiating cells in solid tumours re-enter proliferation after treatment, and does their awakening drive relapse and tumour regrowth? | 4 (2) |
| 2 | Which cell cycle regulators and their upstream signals keep tumour cells dormant or push them back into proliferation, for example CDK inhibitors, cyclins and replication factors? | 6 (5) |
| 3 | How does energy metabolism and glucose use differ between dormant and proliferating tumour-initiating cells, and does that difference explain their resistance to chemotherapy? | 3 (3) |
| 4 | What roles does the glycolytic enzyme alpha-enolase play in tumour growth, metastasis and metabolic rewiring across cancer types, including functions beyond its catalytic activity? | 6 (3) |
| 5 | Which enzymes add, remove or recognise lactyl marks on histone lysine residues, and how does this modification couple glucose metabolism to gene transcription? | 7 (5) |

### Physics (Introduction only)
| # | Question | Cited (OA) |
|---|---|---|
| 1 | How are memristor devices and arrays used to build energy-efficient neuromorphic hardware that avoids the memory bottleneck of von Neumann computers? | 8 (4) |
| 2 | What hardware approaches combine image sensing, data storage and processing in a single device or array for machine vision applications? | 4 (1) |
| 3 | Which light-responsive synaptic devices have been developed to emulate retina-like visual perception and image recognition in brain-inspired vision hardware? | 6 (2) |
| 4 | How do nonlinear or asymmetric conductance changes in synaptic devices affect neural network accuracy, and what techniques achieve linear, precise weight programming? | 4 (2) |
| 5 | How can defect states, photo-induced doping and heterostructures in semiconductors and vanadium oxide films be used to control device conductance with light? | 7 (5) |

### Education (Introduction, Literature review)
| # | Question | Cited (OA) |
|---|---|---|
| 1 | What do university students report as the main benefits and concerns of using generative AI chatbots such as ChatGPT for their studies, including accuracy, over-reliance and shallow learning? | 6 (6) |
| 2 | What did systematic reviews find about how artificial intelligence was applied in universities before ChatGPT, such as student profiling, prediction, intelligent tutoring and adaptive personalisation? | 4 (4) |
| 3 | How does generative AI change university assessment, authorship and what can count as evidence of student learning, beyond simple efficiency gains? | 3 (3) |
| 4 | How do academic self-concept, imagined future selves and identity-based motivation shape the way students approach tasks, accept outside help and develop their own ways of knowing? | 4 (1) |
| 5 | How do theories of autonomy, competence and student engagement versus disaffection explain the quality of learners' motivation and involvement in academic activities? | 3 (0) |

## Review

**Good**
- The questions are on topic, varied (5 different themes per article) and read like real searches.
- No leaks: no author names, years or title phrases.
- All 75 cited papers were matched to DOIs (XML ids, DOIs in the reference text, reference lists).
- The economics "article" was correctly refused: it is a business plan with no literature review and no in-text citations. The agent did not invent questions.

**To discuss**
- **Two questions in one.** Several questions join two asks ("... and does that explain ...?", Biology 1, 3, 5; Physics 4). A tool may answer only one half. Option: allow one ask per question.
- **Small ground truth.** 3 to 8 cited papers per question, while tools return about 10. Measures should allow for this (e.g. "share of tool answers that are cited papers" and "share of cited papers found").
- **Older theory papers are closed.** Education Q4 and Q5 cite classic theory papers from 1986 to 2010, mostly closed access. Fields and themes differ a lot in how OA their ground truth is (here 0% to 100% per question), which the analysis must take into account.
- **Introduction-only articles.** Biology and physics have no separate literature review; all 5 themes come from a 3 to 5 paragraph introduction. This works, but themes are closer together.

## Changes made after the test

| Problem found | Fix |
|---|---|
| No way to record an article that cannot give questions | `"status": "excluded"` with `"exclude_reason"` in the draft; the script saves it as excluded. SKILL.md has a screening step. |
| A Zenodo record (not a journal article) was in the selection | collect-articles now drops repository records (DataCite DOIs). Rerun: exactly the 2 Zenodo records under Oeconomia Copernicana were removed; the other 662 selected articles are unchanged (economics 75 -> 73). |
| Hidden script rules (surnames of all cited authors, 4 title words, 6 paragraph words) | Written out in SKILL.md. |
| Unclear: citation ranges, Introduction-only articles, shared citations, where to copy references from, `--questions-dir`, output format | Clarified in SKILL.md. |

## Not tested yet

- The 3 articles whose publishers block scripts (Elsevier, World Scientific, SAGE): need manual download or the publisher API.
- An HTML-only article.
