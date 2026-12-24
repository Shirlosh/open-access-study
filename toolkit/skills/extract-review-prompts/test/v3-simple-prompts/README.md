# Pilot v3: simple literature-review prompts (8-9 Dec 2026)

Current version. Round 1 below is the first prompt version (kept in `../v2-prompts/`); rounds 2-5 made the topics simple, added the article's angle and kept one idea per topic.

The reworked skill was run on the same 4 pilot articles as v1 (`../v1-questions/`). Each article was done by a separate Claude agent that got only `SKILL.md`. The prompt for every topic is:

> Write a paragraph for the literature review about **<topic>**

Results: `results/<field>/<key>.json`. Word table: `pilot-prompts.docx` (latest round; round 1 is in `../v2-prompts/`). Click-to-highlight page for all pilot articles: `../prompts-checker.html`, online at https://claude.ai/artifact/15iFbRrztW8B1CZ26dYVco.

## Outcome

| Field | Article | Full text | Script runs | Prompts | Cited papers (OA) |
|---|---|---|---|---|---|
| Biology | Glycolytic enolase 1-induced H4K12 lactylation ... (Signal Transduction and Targeted Therapy) | XML | 2 (one topic copied 6 words from its paragraph) | 6 | 42 (33) |
| Physics | Spectrally partitioned all-optical memristors ... (Nano-Micro Letters) | XML | 1 | 10 | 45 (25) |
| Education | Guarded adoption of generative AI in higher education (Int. J. of Educational Technology in Higher Education) | PDF | 1 | 9 | 21 (15) |
| Economics | Business plan filed under Oeconomia Copernicana | PDF | - | excluded | - |

Total: 25 prompts, 108 cited papers, 73 OA (68%). Every cited paper got a DOI.

## The prompts

Latest version (round 5: current skill run fresh on biology and physics; education from round 4).

### Biology (Introduction only)
| # | Topic | Type | Page | Cited (OA) |
|---|---|---|---|---|
| 1 | Stem-like cells driving recurrence in triple-negative breast tumors | descriptive | - | 2 (2) |
| 2 | Awakening of dormant cancer stem cells and tumor regrowth | descriptive | - | 4 (2) |
| 3 | Cell cycle regulators controlling cancer cell dormancy and proliferation | descriptive | - | 6 (5) |
| 4 | Metabolic shifts between dormant and proliferating cancer stem cells | descriptive | - | 3 (3) |
| 5 | Enolase 1 and its role in the glycolytic pathway | descriptive | - | 2 (2) |
| 6 | Enolase 1 as a driver of tumor progression in several cancers | descriptive | - | 5 (2) |
| 7 | Histone lactylation and the enzymes that control it | descriptive | - | 15 (12) |
| 8 | Histone lactylation activating oncogenic gene transcription in tumors | descriptive | - | 3 (3) |
| 9 | Glycolytic enzymes fueling histone lactylation in disease | descriptive | - | 3 (3) |

### Physics (Introduction only)
| # | Topic | Type | Page | Cited (OA) |
|---|---|---|---|---|
| 1 | Neuromorphic computing as an alternative to von Neumann architectures | descriptive | - | 3 (2) |
| 2 | Memristors as artificial synapses for brain-inspired computing | descriptive | - | 5 (2) |
| 3 | In-sensor computing for intelligent visual perception | descriptive | - | 4 (1) |
| 4 | Optoelectronic memristors for neuromorphic vision systems | descriptive | - | 6 (2) |
| 5 | Advantages of light-controlled over electrically controlled memristors | descriptive | - | 4 (2) |
| 6 | Limitations of combined electrical and optical programming in optoelectronic memristors | descriptive | - | 5 (4) |
| 7 | Linear and symmetric weight updates in all-optical memristors for neural networks | descriptive | - | 4 (2) |
| 8 | Wavelength-selective potentiation and depression in optoelectronic synaptic devices | descriptive | - | 4 (2) |
| 9 | Oxygen vacancies and defect engineering for light-controlled memristors | descriptive | - | 7 (5) |
| 10 | Scaling memristors from single devices to large-area crossbar arrays | descriptive | - | 3 (3) |

### Education (Introduction, Literature review)
| # | Topic | Type | Page | Cited (OA) |
|---|---|---|---|---|
| 1 | The evolution of AI applications in higher education | descriptive | 2, 5 | 4 (4) |
| 2 | Student attitudes and ambivalence toward generative AI in higher education | descriptive | 4 | 6 (6) |
| 3 | Benefits and risks of generative AI for student learning | descriptive | 4 | 5 (5) |
| 4 | The impact of generative AI on assessment and pedagogy in higher education | descriptive | 5 | 2 (2) |
| 5 | Academic self-concept and motivation in high-achieving students | theoretical | 5-6 | 1 (0) |
| 6 | Student identity, possible selves and identity-based motivation in AI use | theoretical | 6 | 2 (1) |
| 7 | Self-authorship and intellectual independence in AI-supported learning | theoretical | 6 | 1 (0) |
| 8 | Student epistemic agency in learning with generative AI | theoretical | 6 | 1 (1) |
| 9 | Learner autonomy and competence in motivation when students use AI | theoretical | 7 | 1 (0) |
| 10 | Student engagement and disengagement in learning | theoretical | 7 | 2 (0) |

## Comparison with the mentor's list (education article, topics by ChatGPT)

| Mentor's core topic | Skill (topic number, round 4; for round 6 see the prompts checker) |
|---|---|
| The evolution of AI applications in higher education | 1 |
| Student attitudes and ambivalence toward generative AI | 2 |
| Generative AI adoption, benefits and risks in higher education | 3 |
| Differences in AI adoption across students with different academic characteristics | left out: this is the article's research gap (p4-5), with no citations, so there is no ground truth |
| Generative AI, academic integrity, assessment and authorship | 4 |
| Academic achievement, academic self-concept and motivation | 5 |
| Student identity, possible selves and identity-based motivation | 6 |
| Self-authorship and intellectual independence in AI-supported learning | 7 |
| Epistemic agency in human-AI learning interactions | 8 |
| Learner autonomy, competence, motivation and engagement in AI-supported education | 9 + 10 (split: two theories, different papers) |

After round 4, 8 of the mentor's 10 topics match one-to-one, one is split in two, and one is left out on purpose. (Rounds 1-3 merged his first two; see round 4.) The mentor's topics often add "in AI-supported learning"; the skill keeps the topic as the review treats it (e.g. self-authorship is reviewed as a general theory, not about AI).

## Round 2: simpler wording

Round 1 topics were correct but harder to read than the mentor's: they took the article's jargon and framing ("Engagement and disaffection as dimensions of student motivation"). Step 4 of SKILL.md was rewritten: simple and clear at first glance, pattern "general subject + context" ("The role of X in Y", "The relationship between X and Y"), short lists of 2-3 related items allowed, Good / Too complex examples. An agent then rewrote only the wording of the same topics.

| Round 1 | Round 2 |
|---|---|
| Early artificial intelligence in education research before generative AI | The evolution of AI applications in higher education |
| Engagement and disaffection as dimensions of student motivation | Student engagement and disengagement in learning |
| Oncogenic roles of enolase 1 in multiple cancers | The role of enolase 1 in cancer |
| Memristor-based neuromorphic computing as an alternative to von Neumann architectures | Memristors for neuromorphic computing |

Caveat: the first version of the new examples was taken from the mentor's list and these articles, so round 2 in education is close to the mentor's partly because the agent saw his wording. The examples in SKILL.md were then replaced with ones from other fields; the next new articles are the fair test.

Also changed: copying 6 words from the paragraph is now a warning (common phrases of the field are fine), 8 words an error; physics topic 8 changed to descriptive (a method, not a theory).

## Review

**Good**
- Short, plain topics that read like real prompts; in review order; pages for the PDF article.
- Close to the mentor's list (above).
- No leaks; all 108 cited papers matched to DOIs.
- The descriptive/theoretical split already shows the expected OA gap: in education, the descriptive topics cite 13 papers, all OA; the theoretical topics cite 8 papers, 2 OA.

**To discuss**
- **Very small ground truth for theory topics.** Four education topics rest on one cited paper. A tool either finds that paper or not; the score is 0 or 1.
- **Large spread in ground-truth size:** 1 to 15 papers per topic (biology 5 has 15, from citation ranges).
- **Number of topics depends on the article:** 6 (biology) to 10 (physics). Dense science introductions give many small topics; the cap of 10 forced one merge in physics.
- **Few theoretical topics outside the social sciences.** Biology and physics are (almost) all descriptive.

## Changes made after the test

| Found | Fix |
|---|---|
| Unclear how big a topic is; when to split a paragraph | SKILL.md: a topic can be a paragraph or one sentence with its citations; split a paragraph with two unrelated subjects; merge neighbouring one-paper theory topics of one argument. |
| A topic repeated later in the review | One topic, both paragraphs, page "2, 5". |
| Descriptive vs theoretical unclear in the sciences | Theoretical = a named theory or model the study builds on; device mechanisms and methods are descriptive. Examples added. |
| A citation at the end of a paragraph that leads into the next topic | Goes with the topic it supports. |
| "No paper titles" was not checked | Script: error if a topic copies 6 words from a cited paper's title. |
| Common words that are also cited surnames ("Long", "Sun") | Explained in SKILL.md (whole-word check). |
| Output format not described in SKILL.md | Added (`ground_truth`, `unresolved_citations`). |

All three articles were checked again with the changed script and still pass.

## Round 3: subject + the article's angle (9 Dec 2026)

Reviewing topic 6 on the comparison page: ours said "Self-authorship and intellectual independence of students", the mentor's GPT list said "... in AI-supported learning". Both are right, but the paragraph reviews self-authorship *because* of AI-supported learning, so the combination is the better topic. Step 4 now asks for the subject (what the cited papers are about) plus the angle (why the author reviews it here), added only when the paragraph makes that link.

| Before | After |
|---|---|
| Self-authorship and intellectual independence of students | Self-authorship and intellectual independence in AI-supported learning |
| Student identity, possible selves and identity-based motivation | Student identity, possible selves and identity-based motivation in AI use |
| The role of enolase 1 in cancer | The role of enolase 1 in cancer metabolism and progression |
| Linearity of synaptic weight updates in optical memristors | Linearity of weight updates in optical memristors for high-precision neural networks |

Kept general where the paragraph makes no link, e.g. education 9 (the article says engagement theory "is not the central explanatory frame") and biology 5 (lactylation enzymes described in general).

Note for the analysis: with the angle a prompt also asks about the article's problem (e.g. AI), so tools may return recent papers on that problem as well as, or instead of, older cited theory papers (Baxter Magolda 2007). This is closer to what the author would really ask, but makes the ground truth harder to hit.

## Round 4: one idea per topic (9 Dec 2026)

Topic 2 of round 3 ("Student attitudes and ambivalence toward generative AI in higher education") merged two ideas of one passage on p4, because they cite many of the same papers. The mentor's list had them as two topics. Decision: keep ideas separate and simple, even when they share citations.

| Topic | Sentences of the passage | Cited |
|---|---|---|
| 2. Student attitudes and ambivalence toward generative AI in higher education | students are neither supporters nor resisters; "students are ambivalent" | Chan & Hu, Jensen, Johnston, Yusuf, Qian, Saude (6) |
| 3. Benefits and risks of generative AI for student learning | benefits (brainstorming, drafting ...) and concerns (hallucination, over-reliance ...) | Chan & Hu, Johnston, Qian, Xia, Yusuf (5) |

SKILL.md Step 3 now says: one idea per topic; split even when ideas share a paragraph and citations; merge only the same idea said twice (or when there are more than 10 ideas). The script's shared-citations warning now says this is fine for different ideas. Only the education article was changed by hand; the biology and physics topics were not re-checked against this rule (physics topic 1 joins two citation groups because of the cap of 10).

## Round 5: fresh run of the current skill (9 Dec 2026)

Biology and physics were run again from scratch with the current SKILL.md (one idea per topic, subject + angle, simple wording), each by a new agent that saw only SKILL.md. Education keeps its round-4 topics.

| Field | Prompts | Cited (OA) | Script runs | Notes |
|---|---|---|---|---|
| Biology | 9 (was 6) | 43 (34) | 2 (one warning: topic listed 4 items) | Splits that were merged before: TNBC stem cells vs awakening of dormant cells; enolase 1 in glycolysis vs in tumour progression; lactylation enzymes vs lactylation in tumours. |
| Physics | 10 | 45 (25) | 1 | Old topic 1 split (neuromorphic computing vs memristors as synapses); to stay at 10, defect engineering and oxygen vacancies merged (neighbouring sentences, same problem). |

All topics: 29 prompts, 113 cited papers, 78 OA (69%).

Clarified in SKILL.md after this run: which ideas to merge when there are more than 10 (neighbouring sentences about the same thing); the angle may be the subject's usual setting; an uncited sentence may supply the angle but not the subject; `paragraph` may hold only the sentence(s) of the topic.


After round 5 the biology `paragraph` fields were narrowed to each topic's own cited sentences (three topics had each copied the whole paragraph), so each topic highlights its own text in the prompts checker. SKILL.md Step 5 now asks for this.


## Decision: research gap (11 Dec 2026)

The mentor's GPT list had a topic for the research gap ("Differences in AI adoption across students with different academic characteristics"). It cites no papers, so it has no ground truth. Decision: no citations, no prompt. SKILL.md Step 3 now says this explicitly, with this passage as the example, and asks to list dropped uncited topics in `notes`. (Considered and not taken for now: keeping gap topics as extra prompts with no ground truth, used only for the OA share of what tools return.)


## Round 6: education re-run from scratch (11 Dec 2026)

The education topics had been edited round by round (rounds 1-4), partly by hand, and topic 9 read badly ("Learner autonomy and competence in motivation when students use AI"). The round-4 topics are saved in `saved/education-round4-topics.md` (and the JSON files next to it). Before the re-run, the examples in SKILL.md that came from this article were replaced by examples from other fields, so the run was blind. One agent then ran the current skill from scratch; it passed on the first run.

| # | Topic | Type | Page | Cited (OA) |
|---|---|---|---|---|
| 1 | The impact of generative AI on assessment and student success in higher education | descriptive | 2, 4, 5 | 3 (3) |
| 2 | The evolution of AI in higher education before and after generative AI | descriptive | 2, 5 | 4 (4) |
| 3 | Early hopes and fears about generative AI in higher education | descriptive | 4 | 4 (4) |
| 4 | Student views on the benefits and risks of generative AI at university | descriptive | 4 | 6 (6) |
| 5 | Academic self-concept and motivation in high-achieving students | theoretical | 5-6 | 1 (0) |
| 6 | Possible selves and identity-based motivation in student AI use | theoretical | 6 | 2 (1) |
| 7 | Self-authorship and generative AI assistance in student learning | theoretical | 6 | 1 (0) |
| 8 | Epistemic agency in students' use of generative AI | theoretical | 6 | 1 (1) |
| 9 | Self-determination theory, autonomy and competence in AI-supported learning | theoretical | 7 | 1 (0) |
| 10 | Engagement and disaffection in student AI use | theoretical | 7 | 2 (0) |

Compared with round 4:
- Clearer theory topics: "Self-determination theory, autonomy and competence in AI-supported learning" (was the clumsy topic 9), "Epistemic agency in students' use of generative AI".
- New topic 1 ("assessment and student success") comes from a cited sentence on p2 that states the article's problem, and comes back on p4-5. Borderline: it is close to the study's aim.
- The p4 passage is split differently: 3 "Early hopes and fears about generative AI" (public discourse) and 4 "Student views on the benefits and risks" (with ambivalence). Round 4 split it into attitudes vs benefits/risks. The mentor's two GPT topics both match topic 4; topic 3 has no GPT match.
- Engagement and disaffection now gets the angle "in student AI use", although the article says this theory is not its main frame.
- Same 25 cited papers (19 OA) as round 4.

## Round 7: outside reviewer's comments (22 Dec 2026)

A colleague of the mentor read the pilot topics (they did not really check physics, mathematics and biology, which are outside their field). Four topics were reworded by hand; paragraphs and cited papers did not change. The earlier files are `saved/*-round6*`.

| Topic | Before | After | Why |
|---|---|---|---|
| Computer science 4 | Deep learning object detection for fruit and tree monitoring in orchards | Uses and limitations of deep learning object detection in orchards | the paragraph ends with a cited limitation |
| Biology 1 | The role of cancer stem cells in aggressive breast tumors | The role of cancer stem cells in the aggressiveness of triple-negative breast cancer | the text and both cited papers are about triple-negative breast cancer |
| Education 1 | The impact of generative AI on assessment and student success in higher education | The impact of generative AI on what counts as student learning and achievement | "student success" did not match the passages |
| Education 2 | The evolution of AI in higher education before and after generative AI | AI applications in higher education before generative AI | the passages are mainly about the earlier period |

The reviewer also said a topic is missing in education, without naming it. Decision: no topic added.

SKILL.md got three rules: cover the paragraph's whole cited message (Step 4), keep the specific subject (Step 4), and join passages from different pages only when they make the same point (Step 3).

Physics, mathematics and psychology were re-read against these rules. Open: physics 9 names "vanadium oxide devices", which comes from the titles of its cited papers; its paragraph does not mention vanadium oxide.


## Round 8: all pilot articles re-run with the new rules (22 Dec 2026)

All 6 articles were run again from scratch with the round 7 SKILL.md, each by a new agent told to read only SKILL.md and a clean copy of its article (no earlier topics, no reviewer comments). The round 7 files are `saved/*-round7*`.

| Field | Topics (was) | Main change |
|---|---|---|
| Education | 10 (10) | old 1 split into identity/achievement and assessment; old 3 and 4 merged |
| Biology | 9 (9) | wording |
| Computer science | 8 (9) | old 8 and 9 merged |
| Physics | 10 (10) | old 1 split; old 3 and 4 merged; topic 9 no longer names vanadium oxide |
| Psychology | 8 (8) | wording |
| Mathematics | 6 (8) | old 5 and 6 merged; the "for further recent studies, we refer to ..." sentence gives no topic |

- None of the reviewer's four problems came back. The rules were written from comments on these same articles, so this is not an independent test: try the skill on unseen articles before the full run.
- Cited papers are the same in five articles; mathematics has 4 fewer (the dropped sentence).
- Weaker than before: computer science 8 joins lightweight models and knowledge distillation; psychology 2 no longer says "meta-analyses".
- One change by hand: Cohen (1988) removed from psychology 2. It is a statistics book, and the DOI found for it belongs to a review of the book.


## Rounds 9-11: tie-break rules, author check, repeated runs (22 Dec 2026), current topics

Rules added to SKILL.md: count the papers when unsure whether to split or merge (also for two problems with the same method); name the kind of evidence only when the evidence is the point; "see also" sentences give no topic. All runs were blind (a new agent, only SKILL.md and a clean copy of the article). The round 8 files are `saved/*-round8*`.

- **Round 9** (computer science, psychology, twice each): both runs gave the same groups of papers.
- **Round 10** (all 6, once): 47 of 51 topics rest on the same papers as round 8.
- **Round 11** (psychology, mathematics, twice each, after the last two rules): mathematics 6 and 6 topics, same groups as round 8; psychology 8 and 9 topics (one topic split in two), same 30 papers.

**Current topics:** education, biology, physics and computer science from round 10; mathematics and psychology from round 11, run A. The psychology grouping is the one 4 of 6 runs gave. Education, biology, physics and computer science were not re-run with the last two rules.

| Field | Topics (round 8) | Main change |
|---|---|---|
| Education | 9 (10) | achievement/identity and assessment are one topic again: the assessment part has no cited paper of its own |
| Biology | 9 (9) | wording |
| Computer science | 9 (8) | lightweight models and knowledge distillation are separate again |
| Physics | 10 (10) | wording |
| Psychology | 8 (8) | topic 2 says "meta-analyses" again |
| Mathematics | 6 (6) | wording |

- The cited papers of every article are the same as in round 8. What varies between runs is how finely a passage is split, not which papers are found.
- `finalize_prompts.py`: a Crossref match must have the reference's first author (this stopped Cohen 1988 being matched to a book review) and must not be a correction notice unless the reference is; cited authors' surnames are now checked also when the reference list has no author names; malformed DOIs are errors, DOIs missing from OpenAlex are warnings; accented names count as one word; names keep their capital in the prompt.

## Added example: a pure mathematics article (24 Dec 2026)

The first mathematics article is close to physics, so a second one was added to the prompts checker: Goginava and Mukhamedov (2026), "Weak-type inequalities for maximal operators associated with sequences on bounded Vilenkin groups", Constructive Mathematical Analysis, 10.33205/cma.1893230. The Journal of Algebra is not in our journal list. One blind run with the current skill: 6 topics, 39 citations (31 different papers, 10 OA).

- Topic 2 (Cesaro means) has 26 of the 39 citations: they come from one "studied by many authors, including ..." sentence.
- Four old or unpublished references have no DOI and are left out of the ground truth.
- The skill has no rule for theorems and proofs inside the Introduction; the run skipped them and kept reading to the end of Section 1.

## Open questions (education pilot vs the mentor's GPT list, 11 Dec 2026)

These were notes on the prompts checker page; they are kept here instead. Topic numbers are round 6.

1. **Topic 4 vs two GPT topics.** GPT has "Generative AI adoption, benefits, and risks in higher education" and "Student attitudes and ambivalence toward generative AI"; ours has one topic, "Student views on the benefits and risks of generative AI at university". Should this passage give one prompt or two? (Round 4 had two: attitudes, and benefits/risks.)
2. **Topic 3 has no GPT match.** "Early hopes and fears about generative AI in higher education" (public discourse, p4). Keep as its own prompt, or join with topic 4?
3. **Topics 9 and 10 vs one GPT topic.** GPT's "Learner autonomy, competence, motivation, and engagement in AI-supported education" covers both of our theory topics (self-determination theory; engagement and disaffection), which cite different papers. One prompt or two?
4. **Topic 1 is close to the study's aim.** "The impact of generative AI on assessment and student success in higher education" comes from a cited sentence on p2 that states the article's problem. Keep?
5. **Single-paper theory topics.** Topics 5, 7, 8 and 9 rest on one cited paper each (three of them closed). Enough ground truth?
6. **Angle on a side theory.** Topic 10 has "in student AI use", although the article says engagement theory is not its main frame.
7. **Research gap.** GPT's "Differences in AI adoption across students with different academic characteristics" has no citations, so we give no prompt (decided). Still open: use gap topics as extra prompts without ground truth, only for the OA share of tool answers?

## Round 7: all pilot articles with the current skill (11 Dec 2026)

Biology and physics were re-run from scratch (round-5 topics saved in `saved/`), and three new pilot articles were added: computer science (Elsevier), psychology (SAGE) and mathematics (World Scientific). Their PDFs were saved by hand: the publishers block scripted downloads (see `scripts/fetch_fulltext.py`). One agent per article, blind; all passed in 1-2 runs. Economics stays excluded (business plan).

**Biology** (9 topics)

| # | Topic | Type | Cited (OA) |
|---|---|---|---|
| 1 | The role of cancer stem cells in aggressive breast tumors | descriptive | 2 (2) |
| 2 | Awakening of dormant cancer stem cells and tumor regrowth after chemotherapy | descriptive | 4 (2) |
| 3 | Cell cycle regulators controlling dormancy and reactivation of tumor cells | descriptive | 6 (5) |
| 4 | Metabolic differences between dormant and active cancer stem cells | descriptive | 3 (3) |
| 5 | The role of enolase 1 in glycolysis and lactate production | descriptive | 2 (2) |
| 6 | Enolase 1 overexpression and tumor progression in multiple cancers | descriptive | 5 (2) |
| 7 | Histone lactylation and the enzymes that control it | descriptive | 15 (12) |
| 8 | Histone lactylation driving oncogene transcription in tumors | descriptive | 3 (3) |
| 9 | Glycolytic enzymes supplying lactate for histone lactylation | descriptive | 3 (3) |

**Physics** (10 topics)

| # | Topic | Type | Cited (OA) |
|---|---|---|---|
| 1 | Memristor-based neuromorphic computing beyond von Neumann architectures | descriptive | 8 (4) |
| 2 | In-sensor computing for intelligent machine vision | descriptive | 4 (1) |
| 3 | Optoelectronic memristors for neuromorphic vision systems | descriptive | 6 (2) |
| 4 | Advantages of light-controlled over electrically controlled memristors | descriptive | 4 (2) |
| 5 | Drawbacks of combined electrical and optical programming in optoelectronic memristors | descriptive | 5 (4) |
| 6 | Nonlinear weight updates in all-optical memristors for neural networks | descriptive | 4 (2) |
| 7 | Limits of single-band photoresponse for bidirectional optical weight modulation | descriptive | 4 (2) |
| 8 | Defect engineering in photosensitive semiconductors for optically controlled memristors | descriptive | 4 (3) |
| 9 | Photocarrier control and switching stability in vanadium oxide devices | descriptive | 3 (2) |
| 10 | Large-area fabrication and array integration of memristor devices | descriptive | 3 (3) |

**Computer science** (9 topics)

| # | Topic | Type | Cited (OA) |
|---|---|---|---|
| 1 | Apple production and the move toward robotic orchard management | descriptive | 3 (0) |
| 2 | Hand-crafted computer vision methods for fruit and canopy detection in orchards | descriptive | 4 (2) |
| 3 | Deep learning computer vision for smart agriculture and precision farming | descriptive | 2 (2) |
| 4 | Deep learning object detection for fruit and tree monitoring in orchards | descriptive | 19 (6) |
| 5 | Semantic segmentation for orchard and agricultural scene understanding | descriptive | 7 (6) |
| 6 | Classical semantic segmentation networks and their hardware demands on embedded robots | descriptive | 6 (4) |
| 7 | Knowledge distillation for real-time semantic segmentation and its limits in orchards | descriptive | 6 (1) |
| 8 | Lightweight deep learning models for agricultural perception | descriptive | 3 (3) |
| 9 | Knowledge distillation for lightweight agricultural detection and recognition models | descriptive | 4 (3) |

**Psychology** (8 topics)

| # | Topic | Type | Cited (OA) |
|---|---|---|---|
| 1 | Stereotype threat as an explanation of group differences in academic test scores | theoretical | 4 (0) |
| 2 | Meta-analyses of stereotype threat effects on women's mathematics scores | descriptive | 4 (0) |
| 3 | Publication bias and small-study effects in stereotype threat research | descriptive | 4 (0) |
| 4 | Evidence from preregistered replications of stereotype threat effects | descriptive | 5 (4) |
| 5 | Selective publication, flexible data analysis and preregistration in psychology | descriptive | 4 (1) |
| 6 | Controlling for prior SAT scores in stereotype threat experiments | descriptive | 3 (2) |
| 7 | Problems with ANCOVA when comparing men and women on math tests | descriptive | 7 (0) |
| 8 | Cultural and national differences in stereotype threat effects on women | descriptive | 2 (1) |

**Mathematics** (8 topics)

| # | Topic | Type | Cited (OA) |
|---|---|---|---|
| 1 | The Coulomb–Sobolev space framework for zero-mass Schrödinger–Poisson equations | theoretical | 3 (3) |
| 2 | Ground states of zero-mass Schrödinger–Poisson equations with critical Sobolev growth | descriptive | 3 (1) |
| 3 | Multiple positive solutions of critical Schrödinger–Poisson equations with a spatial weight | descriptive | 2 (1) |
| 4 | Concave weighted perturbations and small solutions in critical Schrödinger–Poisson equations | descriptive | 3 (2) |
| 5 | Critical Choquard equations with concave or concave–convex perturbations in bounded domains | descriptive | 2 (2) |
| 6 | Ground states of upper critical Choquard equations with a power perturbation | descriptive | 2 (2) |
| 7 | Recent results on Schrödinger–Poisson and Choquard equations | descriptive | 4 (4) |
| 8 | Zero-mass Schrödinger–Poisson equations with a Choquard convolution term | descriptive | 3 (1) |

### More open questions from this round
8. **Topics resting on one paper** (non-theoretical) are dropped by the rules. In the psychology replication report this drops the original study being replicated (Johns et al., 2005), arguably the main earlier work. Allow one-paper descriptive topics?
9. **Wrong DOI from automatic lookup.** Cohen (1988), a book, was matched to a 1989 JSTOR book review (psychology topic 2). Book references need a check.
10. **Mathematics has no reference list in Crossref/OpenAlex**; all 22 DOIs were looked up by title. One reference (in press) stayed without DOI.
11. **Generic "see also" citation groups** (maths topic 7, "for further recent studies we refer to [...]") give weak prompts. Drop them?
12. **Noisy ground truth:** some cited papers don't match the claim they support (CS topics 2 and 4). We keep what the authors cite.
13. **The 4-word title-overlap warning** fires on the field's standard names ("zero-mass Schrödinger–Poisson", "breast cancer stem-like cells"). Keep it as a warning only?
14. **Very large topics:** CS topic 4 has 19 papers from one sentence listing crops; biology topic 7 has 15. Split by sub-idea?

