# Tests of extract-review-prompts

Each folder is one version of the skill, tried on the same 4 pilot articles (biology, physics, education, economics).

| Folder | Version | What it makes | Status |
|---|---|---|---|
| `v1-questions/` | v1 (4 Dec 2026) | 5 long research questions per article | replaced |
| `v2-prompts/` | v2 (8 Dec 2026) | up to 10 prompt topics, in the article's own wording | replaced |
| `v3-simple-prompts/` | v3 (8-9 Dec 2026) | up to 10 prompt topics: simple, subject + the article's angle, one idea each | **current** |

Every folder has a `README.md` (report) and `pilot-*.docx` (Word table). v3 also has `results/` (JSON per article).

## Prompts checker

`prompts-checker.html` (open in a browser), online at https://shirlosh.github.io/open-access-study/ (public, GitHub Pages from `docs/index.html`) and https://claude.ai/artifact/15iFbRrztW8B1CZ26dYVco (shared from claude.ai). Tabs switch between the pilot articles; each shows the article's review text beside its v3 topics. Click a topic to highlight the sentences it is based on and list its cited papers (OA or closed).

- **Education (pilot):** Zagami (2026), our topics next to the mentor's GPT topics.
- **Biology, Physics, Computer science, Psychology, Mathematics:** our topics.

To rebuild it after changing topics or adding articles (list them in `ARTICLES` at the top of the script):
```
python toolkit/skills/extract-review-prompts/scripts/build_checker.py . toolkit/skills/extract-review-prompts/test/prompts-checker.html toolkit/skills/extract-review-prompts/scripts/checker_template.html
cp toolkit/skills/extract-review-prompts/test/prompts-checker.html docs/index.html
```
Then commit and push (the public page updates in a minute or two) and republish the artifact.
