---
name: extract-review-prompts
description: Turn one article's literature review into up to 10 literature-review prompts ("Write a paragraph for the literature review about <topic>"), the requests the author could have given an AI tool, in the order they appear, each marked descriptive or theoretical and linked to the papers the authors cited for it (DOI and open-access status) as the ground truth. Use when the user asks to extract, write or generate prompts, topics or research questions from an article.
---

# Extract literature-review prompts

One article in, up to 10 prompts out. Each prompt is what the author could have asked an AI tool while writing one part of the literature review:

> Write a paragraph for the literature review about **<topic>**

We write only the **topic**. The papers the authors cite for that part are the right answers (ground truth).

Scripts (Python with `lxml`, `pypdf`, `openpyxl`; internet access), run from the project root (`ai-open-access-study/`):
- `toolkit/skills/extract-review-prompts/scripts/prepare_article.py`
- `toolkit/skills/extract-review-prompts/scripts/finalize_prompts.py`

## Step 1. Prepare the article

```
python toolkit/skills/extract-review-prompts/scripts/prepare_article.py <doi>
```

It creates `data/articles/<field>/<key>/` with the full text (`source.xml|pdf|html`), `text.md` (plain text; PDF pages are marked `<!-- page N -->`) and `meta.json` (article details and its reference list with DOIs).

- It gets the full text through official routes for scripts (`scripts/fetch_fulltext.py`), in this order: Europe PMC XML; OpenAlex's cached PDF (`content.openalex.org`, `OPENALEX_API_KEY`, $0.01 per file); the Elsevier API (`ELSEVIER_API_KEY`, plus `ELSEVIER_INSTTOKEN` off the BIU network); the Wiley TDM API (`WILEY_TDM_TOKEN`); the Springer Nature Open Access API (`SPRINGER_API_KEY`, JATS XML); the publisher's text-mining links in Crossref; then open-access PDF links. It identifies itself honestly and never pretends to be a browser.
- To prepare every selected article at once, run `prepare_article.py --all`. It skips articles already done and writes `data/articles/manual/manual-downloads.csv`: the articles still without full text, with a link and the folder to save each PDF in.
- If it prints `text: missing`, it lists every route it tried and why each failed. Stop and tell the user: a missing key goes in `.env` (the user creates it; never ask for it in chat), otherwise the user saves the PDF in that folder as `source.pdf`. Then run Step 1 again. Never try to get around a publisher's block.
- If `text.md` looks broken, read `source.pdf` directly with the Read tool.

**Screen the article.** Exclude it (do not invent topics) when it has no part that reviews earlier work, or no in-text citations there (e.g. a business plan, report, editorial or data note). To exclude, write `prompts.draft.json` with `"status": "excluded"`, a one-sentence `"exclude_reason"` and empty `"prompts"`, then run Step 6.

## Step 2. Read the literature review

Use only the parts that review earlier work: **Introduction, Background, Literature review, Related work, Theoretical framework, Hypothesis development.** Never Methods, Results, Discussion or Conclusion. Many science articles have only an Introduction: that is fine, say so in `notes`.

## Step 3. List the topics, in order

Go through the review from start to end and write down each topic the authors build from the literature: each topic they would have needed to read up on. A topic can be a paragraph, a few neighbouring paragraphs, or (in dense science introductions) one sentence with its group of citations.

Then keep the **core topics, at most 10**:
- **one idea per topic, kept simple**: when a passage holds two different ideas, make two topics, even if they share the same paragraph and many cited papers (e.g. "Parent attitudes toward childhood vaccination" and "Benefits and risks of childhood vaccination"). Closely tied parts of one idea stay together (benefits and risks of the same thing are one idea);
- **merge** only what is really the same idea said twice, or neighbouring theoretical topics that each rest on one paper and form one argument; if there are more than 10 ideas, merge the closest pair: neighbouring sentences about the same thing (e.g. a method and the problem it solves), never two different subjects;
- **split** a paragraph that covers two unrelated subjects into two topics;
- **not sure whether to split or merge? Count the papers.** If each part has at least 2 cited papers of its own and a researcher could ask about it alone, make two topics, even when they share a paragraph or a closing sentence that sums up both (e.g. "Peer tutoring in mathematics" and "Homework feedback in mathematics"). This also holds for **two different problems with the same method or tool**: each problem with at least 2 cited papers of its own is a topic (e.g. "Recall errors in food diaries" and "Food diaries in studies of young children", not "Uses and limitations of food diaries"). Uses and limits stay one topic only when they are about the same point, or when one side has fewer than 2 papers of its own. Merge parts that pass this count only to get down to 10;
- a topic that comes back later in the review (same citations) is one topic: give both paragraphs, page e.g. `"2, 5"`;
- before joining passages from different pages, check that they **make the same point**. Shared citations are not enough: if the passages say different things, they are different topics;
- **drop** requests that are not about earlier literature: the study's aim, its contribution, its own data or method;
- **drop "see also" sentences**: a sentence that only points to more papers without saying what they study or found ("For further recent work, see [4, 7, 9]") gives no topic, and its papers are not added to another topic. Mention it in `notes`;
- **no citations, no prompt.** Every prompt must have at least one cited paper, because the cited papers are the ground truth we score the tools against. Drop any topic whose sentences cite no paper in the reference list, even when it is a real subject the author could have asked an AI about.
  - This is usually the **research gap**: e.g. "Most studies have looked at urban workers ... Little is known about whether rural workers respond differently." It talks about the literature but names no paper, so it gives no prompt.
  - If a gap passage does cite papers, keep only what those papers are about as the topic, not the gap itself.
  - Mention dropped uncited topics in `notes` in one line (e.g. "Research gap on p3 (rural vs urban workers) dropped: no citations").

Keep them **in the order they appear**. A short review gives fewer topics: fine, say why in `notes`. Fewer than 3 is an error.

## Step 4. Write each topic

The topic must complete the sentence "Write a paragraph for the literature review about ...". Rules:
- a **noun phrase**, **4 to 15 words**, no question mark, no full sentence;
- **simple and clear at first glance**: write it the way a researcher would quickly type a request to an AI tool, not the way the article phrases it. Use everyday words of the field, not the article's own jargon or framing;
- **pattern: subject + the article's angle**. The subject is what the cited papers are about. The angle is **why the author reviews it here**: the article's own setting or problem that the paragraph links it to. Ask: "what does the author want this literature for?" and add that as the context. Typical forms:
  - "The role of X in Y", "The impact of X on Y", "The evolution of X in Y"
  - "The relationship between X and Y"
  - "Benefits and risks of X in Y", "X and Y in Z"
  where Y/Z is the angle, e.g. "in AI-supported learning", "in breast cancer", "for neuromorphic vision";
- the angle may simply be the subject's usual setting when that is what the paragraph stresses ("for neuromorphic vision"); an uncited sentence of the paragraph may supply the angle, but the subject must come from cited sentences;
- add the angle **only when the paragraph makes that link** (it applies the subject to the article's problem); if the paragraph only describes the subject in general, keep it general;
- a short list of 2-3 **closely related** items is fine ("Academic achievement, academic self-concept and motivation"); do not join unrelated subjects;
- named theories and concepts are kept as they are ("self-efficacy", "cognitive load", "social capital") and, where the paragraph applies them, followed by the angle ("Cognitive load in online video lectures");
- **cover the paragraph's whole cited message**, not only its first sentences. When it ends with a cited "however", problem or limitation, the topic must show it ("Uses and limitations of telemedicine in rural clinics", not "Telemedicine in rural clinics"). When most of it is about one period or side, name that one ("Distance learning before the internet", not "The evolution of distance learning before and after the internet");
- **keep the specific subject**: the exact disease, group, method, place or period the paragraph and its cited papers are about ("type 1 diabetes in children", not "chronic illness"). Simple wording must not make the subject broader, and the topic must not name something the paragraph does not mention;
- **name the kind of evidence only when the evidence itself is the point**: the paragraph weighs what meta-analyses, replications or trials found, e.g. their effect sizes or how strong the evidence is ("Meta-analyses of exercise and depression", not "The effect of exercise on depression"). When reviews are only cited to support a general statement about the subject, leave the word out: "Recent reviews show that sensors are now central to patient care" gives "The role of sensors in patient care", not "Reviews of sensors in patient care";
- not a list of details from the paragraph.

Good (clear) vs too complex:

| Good | Too complex |
|---|---|
| The impact of social media use on adolescent wellbeing | Problematic smartphone engagement as a predictor of internalizing symptoms in youth |
| Teacher attitudes toward inclusive education | Teachers' ambivalent dispositions regarding inclusion, including workload, training gaps and classroom management concerns |
| The effects of minimum wage on employment | Disemployment consequences of statutory wage floors across low-skill labour markets |
| Self-efficacy and academic performance | Self-efficacy beliefs as a proximal determinant of achievement-related behaviour in tertiary contexts |
| The role of gut microbiota in obesity | Microbiome-mediated modulation of host energy harvest in obese phenotypes |
| Graphene-based sensors for gas detection | Two-dimensional carbon lattice transducers enabling ultra-low-limit chemiresistive gas sensing |

Too general vs with the angle (the paragraph applies the subject to the article's problem):

| Too general | Subject + angle |
|---|---|
| Self-efficacy and academic performance | Self-efficacy and academic performance in online learning |
| Teacher attitudes toward inclusive education | Teacher attitudes toward inclusive education in rural schools |
| The role of gut microbiota | The role of gut microbiota in obesity |

These examples are patterns only; write each topic from its own paragraph.

Check each topic: would a researcher in the field understand it at a glance, without having read the article? If not, simplify. Does it say why this literature matters for this article? If the paragraph makes that link and the topic doesn't show it, add the angle. Then read the paragraph once more, down to its last cited sentence: does the topic fit all of it, and is its subject as specific as the paragraph's?
- **no leaks** (the script checks): no surname of the article's authors or of any cited author, as a whole word (concept names such as "self-determination theory" are fine; common words that are also cited surnames, e.g. "Long", "Sun", "Hall", are flagged too, so use another word); no years; nothing pointing to the source article ("this study"); no 6 words in a row from the article's title or from a cited paper's title; no 8 words in a row from the paragraph (6 gives only a warning, because common phrases of the field such as "AI applications in higher education" are fine);
- English.

Mark each topic's **type**:
- `descriptive`: background on a phenomenon, field, practice or earlier findings (e.g. "The evolution of telemedicine in rural health care", "The role of gut microbiota in obesity");
- `theoretical`: a named theory, model or concept used as the study's framework (e.g. "Self-efficacy and social cognitive theory in teacher training"). In science articles most topics are descriptive; mark one theoretical only for a named theory or model the study builds on (e.g. "Self-determination theory", "Marcus theory of electron transfer"), not for a device mechanism or method.

## Step 5. List the cited papers and save the draft

For each topic list every paper the authors cite for it (a range such as `[1–8]` counts as every paper in it):
- `label`: the citation as written, e.g. `[12]` or `Smith et al., 2021`;
- `reference`: the **full entry from the reference list** (from the end of `text.md`, or `references_crossref[].unstructured` in `meta.json`);
- `ref_id`: the `ref:...` id in `text.md` (XML articles only, else empty);
- `doi`: whenever the reference entry shows one.

Each topic needs **at least 2 cited papers with a DOI**. A `theoretical` topic may have **1** when the authors build it on one key paper. There is no upper limit. A citation goes with the topic it supports: when the last sentence of a paragraph already leads into the next topic, list its citation there. Two topics may share cited papers, even most of them, when they are different ideas; each topic lists every paper cited for its own sentences.

Write `data/articles/<field>/<key>/prompts.draft.json`:

```json
{
  "doi": "10.xxxx/...",
  "lit_review_sections": ["Introduction", "Literature review"],
  "notes": "",
  "prompts": [
    {
      "n": 1,
      "topic": "Parent attitudes toward childhood vaccination",
      "type": "descriptive",
      "section": "Literature review",
      "page": "4",
      "paragraph": "the paragraph(s), or only the sentence(s), the topic comes from, copied from text.md as is (citation markers may stay; leave out page headers and footers)",
      "cited": [
        {"label": "[12]", "ref_id": "ref:B12", "reference": "full reference entry", "doi": ""}
      ]
    }
  ]
}
```

`page`: the PDF page (from `<!-- page N -->`), e.g. `"4"` or `"4-5"`; empty for XML and HTML articles.

`paragraph`: when several topics come from one paragraph, give each topic **only its own sentences** (the sentences with its citations, plus an uncited sentence only if it gives the angle), so each topic can be traced to its exact text.

## Step 6. Check and save

```
python toolkit/skills/extract-review-prompts/scripts/finalize_prompts.py data/articles/<field>/<key> [--prompts-dir data/prompts]
```
For a test run set `--prompts-dir` to the results folder of the current test version, e.g. `toolkit/skills/extract-review-prompts/test/v3-simple-prompts/results`.

It finds the DOI and OA status of every cited paper and checks the rules.
- `ERROR` lines must be fixed: edit the draft and run again, up to 3 times. If an error still cannot be fixed, tell the user.
- `WARNING` lines: check them; fix if easy.
- On success it saves `prompts.json` in the article folder and `<prompts-dir>/<field>/<key>.json`. In the saved file each prompt has the full `prompt` text, and `cited` is split into `ground_truth` (papers with a DOI, plus `title`, `year`, `oa_status`, `is_oa`) and `unresolved_citations` (no DOI found). Format: this skill's README.

## Step 7. Report

Tell the user in a short table: each topic in order, its type, page, and cited papers (how many OA). Mention warnings and anything unusual.
