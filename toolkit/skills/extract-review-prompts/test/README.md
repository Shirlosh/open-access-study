# Pilot test v2: literature-review prompts (8 Dec 2026)

The reworked skill was run on the same 4 pilot articles as v1 (`v1-questions/`). Each article was done by a separate Claude agent that got only `SKILL.md`. The prompt for every topic is:

> Write a paragraph for the literature review about **<topic>**

Results: `results/<field>/<key>.json`. Word table: `pilot-prompts-simple.docx` (latest round; `pilot-prompts.docx` is round 1). Interactive comparison for the education article: `zagami-compare.html` (click a topic to highlight its sentences).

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

| Mentor's core topic | Skill (topic number, latest) |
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
