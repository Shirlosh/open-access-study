# Extract review prompts skill

Turns one article into **up to 10 literature-review prompts**, each with its **ground truth**: the papers the authors cited for that part of their literature review, with DOI and open-access status.

## The idea

Each prompt is a request the author could have given an AI tool while writing the review:

> Write a paragraph for the literature review about **<topic>**

We write only the topic. Each prompt is later given to the AI and search tools, and the papers they bring are compared with the papers the authors really cited, and with the OA status of both.

The prompts are reconstructed from the review ("plausible literature-review prompts"), not the prompts the author really used.

### Changed from v1 (8 Dec 2026)

The first version wrote 5 long research questions per article (`test/v1-questions/`). Following the mentor's example (topics written by ChatGPT for the education pilot article), it now writes short topics:

| | v1: questions | v2: prompts |
|---|---|---|
| Form | Question, 12-40 words, often with a list of details | Topic that completes "Write a paragraph for the literature review about ...", 4-15 words |
| Number | 5 per article | Up to 10 topics, one simple idea each |
| Order | Any | Order of the review, with page |
| Type | - | Descriptive (background) or theoretical (framework) |

## Method

| Step | Who | What |
|---|---|---|
| 1. Prepare | script `prepare_article.py` | Downloads the full text (Europe PMC XML, else OpenAlex's cached PDF, else publisher APIs and open-access links, else publisher web page; `--all` does every selected article and writes the manual-download list), makes `text.md`, and gets the reference list with DOIs from Crossref and OpenAlex. If nothing can be downloaded, the PDF is added by hand. |
| 2. Read | Claude | Reads only the parts that review earlier work: Introduction, Background, Literature review, Related work, Theoretical framework, Hypothesis development. |
| 3. Topics | Claude | Lists the topics in order, one simple idea each (split even when ideas share citations), drops gap/aim/contribution and topics without citations; keeps at most 10. |
| 4. Write | Claude | Writes each topic as a short plain phrase and marks it descriptive or theoretical. |
| 5. Citations | Claude | Lists the cited papers of each topic, copying their reference-list entries. |
| 6. Check and save | script `finalize_prompts.py` | Finds each cited paper's DOI and OA status, checks the rules, saves `prompts.json` in the article folder. |

### Rules (checked by the script)

| Rule | Why |
|---|---|
| 3 to 10 prompts, numbered in review order | Core topics only; the order shows where each comes from. |
| No citations, no prompt: topics whose sentences cite no paper (usually the research gap) are dropped and listed in `notes` | The cited papers are the ground truth; without them a prompt cannot be scored. Decided 11 Dec 2026 after comparing with the mentor's GPT list, which kept the research gap as a topic. |
| Topic: noun phrase of 4 to 15 words, not a question or sentence | It must complete the fixed prompt. |
| Simple and clear: general subject + context, everyday words of the field (not checked by the script; examples in SKILL.md) | Like a real request to an AI tool; the mentor's example. |
| Type `descriptive` or `theoretical` | Two aims of a literature search: background vs framework. Theory topics tend to cite older, more often closed papers. |
| At least 2 cited papers with a DOI (1 allowed for a theoretical topic) | Enough right answers, checked automatically. A theory is often built on one key paper. |
| No author surnames, years, source-article phrases (6 words from the title or a cited title, 8 from the paragraph), "this study" | Otherwise the tool finds the papers by name, not by topic. 4 words shared with the title is only a warning, because short topics naturally share the field's words. |
| Topics not nearly the same | Variety. Wording alike or mostly the same cited papers gives a warning. |

Papers cited without a DOI (books, reports) are kept in the file but left out of the ground truth.

## Output: one file per article

`data/articles/<field>/<key>/prompts.json`

```json
{
  "article": {"doi": "...", "field": "education", "journal": "...", "title": "...", "publication_date": "..."},
  "status": "ok",
  "prompt_template": "Write a paragraph for the literature review about <topic>",
  "lit_review_sections": ["Introduction", "Literature review"],
  "prompts": [
    {
      "prompt_id": "10.1186_s41239-026-00625-6-p1",
      "n": 1,
      "topic": "Student attitudes and ambivalence toward generative AI",
      "prompt": "Write a paragraph for the literature review about student attitudes and ambivalence toward generative AI",
      "type": "descriptive",
      "section": "Literature review",
      "page": "4",
      "paragraph": "original text",
      "ground_truth": [
        {"label": "Chan & Hu, 2023", "doi": "10.xxxx/...", "title": "...", "year": 2023,
         "oa_status": "diamond", "is_oa": true, "resolved_by": "doi in reference text"}
      ],
      "unresolved_citations": []
    }
  ]
}
```

## Files

| File | Contents |
|---|---|
| `SKILL.md` | Steps Claude follows |
| `scripts/prepare_article.py` | Full text and references for one or more DOIs, or `--all` |
| `scripts/fetch_fulltext.py` | The download routes, tried in order (run alone with a DOI to see which route works) |
| `scripts/finalize_prompts.py` | DOI resolution, rule checks, saving |
| `scripts/build_checker.py`, `scripts/checker_template.html` | Prompts checker page (click a topic to highlight its sentences); see `test/README.md` |
| `scripts/make_word_table.py` | Word table of results: `python .../make_word_table.py <results_dir> <out.docx>` (heading text is set for the pilot) |
| `test/` | One folder per version: `v1-questions/`, `v2-prompts/`, `v3-simple-prompts/` (current); see `test/README.md` |

Article folders (`data/articles/<field>/<key>/`) hold `source.*`, `text.md`, `meta.json`, `prompts.draft.json`, `prompts.json` (and the v1 `questions.*` files for the pilot articles). The downloaded `source.*` files are not pushed to GitHub (see `.gitignore`).

## Full-text availability (survey of the 664 selected articles)

| Field | In PubMed Central (XML) | Direct OA PDF link |
|---|---|---|
| Biology | 62 | 52 |
| Computer science | 12 | 32 |
| Economics | 0 | 65 |
| Education | 15 | 71 |
| Mathematics | 0 | 41 |
| Physics | 21 | 60 |
| Psychology | 25 | 58 |

Articles with neither are tried through the publisher's web page; the rest need a manual download.

### Test of the prepare step (4 Dec 2026): first selected article of each field

| Field | Publisher | Full text | References with DOI (Crossref / OpenAlex) |
|---|---|---|---|
| Biology | Springer Nature | XML (Europe PMC) | 63 / 63 |
| Physics | Springer | XML (Europe PMC) | 54 / 54 |
| Education | Springer | PDF | 24 / 23 |
| Economics | Zenodo | PDF | 0 / 0 (resolved later by Crossref search) |
| Computer science | Elsevier | **missing**: publisher refuses scripts (403) | 60 / 59 |
| Mathematics | World Scientific | **missing**: publisher refuses scripts (403) | 0 / 0 |
| Psychology | SAGE | **missing**: publisher refuses scripts (403) | 78 / 72 |

- Elsevier, Wiley, Taylor & Francis, SAGE and World Scientific refuse automated downloads. About **200 of the 664** selected articles are from these publishers and not in PubMed Central (Elsevier 138, Wiley 30, Taylor & Francis 22, World Scientific 4, SAGE 4). Options: download by hand into the article folder as `source.pdf`, or use Elsevier's official text-mining API (free key for academic use) for the Elsevier ones.
- On this network Python's `requests` library fails certificate checks (the company network re-signs secure traffic), so the scripts use Python's built-in `urllib`, which uses the Windows certificate store.

### How citations are resolved to DOIs (in order)

1. DOI written in the draft or in the reference entry.
2. XML reference id (`ref:CR12`), directly or through the Crossref reference with the same id.
3. Title match against the article's reference list in Crossref and OpenAlex (at least 70% of title words).
4. Crossref search with the reference text, accepted only with at least 85% of title words and the same year (within 1). Tested: Fama & French 1993 and Kahneman & Tversky 1979 found; "Attention is all you need" (no DOI) correctly left unresolved instead of matching a 2025 copy.

## Open points

- Which model writes the prompts (bias if the same model is also tested): to decide with the mentor.
- Pilot: v1 (questions) in `test/v1-questions/`, v2 (first prompts) in `test/v2-prompts/`, v3 (current, simple prompts) in `test/v3-simple-prompts/`.
