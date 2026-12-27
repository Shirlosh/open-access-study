# Asking the AI tools: plan and answer format

The last step of the study. For each article, and for each of its topics, ask every tool for papers and save what it answers.

## Setup on a new computer

The article texts are not on GitHub. Before extracting prompts:

1. Copy `articles-text-for-other-computer.zip` from the first computer and extract it into this repo folder. It adds `data/articles/<field>/<key>/text.md` and `.claude/skills/`.
2. Create `.env` with `OPENALEX_API_KEY=...` (the user does this; never ask for keys in chat).
3. Do not download articles again and do not run `prepare_article.py`: everything reachable is already there. Four articles have no text and are skipped: `mathematics/10.1007_s12190-026-02866-0`, `mathematics/10.4171_emss_123`, `mathematics/10.4171_emss_135`, `physics/10.1103_wbfq-qqz5`.

## Step A. Prompts

Use the `extract-review-prompts` skill from Step 2 on, one article at a time. The result is `data/articles/<field>/<key>/prompts.json`. An article that already has this file is done.

## Step B. Ask the tools

- **Use the real websites** (through Chrome), not an API. We want the answer an ordinary user gets; an API gives the model without the website's search, tools and settings.
- **A new conversation for every topic**, so one answer cannot affect the next. Memory and personalisation off, or a temporary chat, where the tool allows it.
- **Same wording for every tool**, only the topic changes. The topic is the `topic` field in `prompts.json`:

  > Find the top 10 papers (by relevance) related to the following topic: <topic>

- **Start with the pilot:** one topic in each tool, then the 7 articles that already have prompts, then the rest.
- Tools: see `docs/model-cutoffs.md`. Write down the model name shown on the screen each time.
- The user signs in and accepts any terms. If a tool shows a CAPTCHA, a usage limit or a block, stop and tell the user; never try to get around it.

### Still open

- Final wording of the question (fix it before the pilot counts as data).
- ChatGPT free: logged out, a second account, or leave it out.
- Whether to ask each topic more than once, to measure how much answers change.

## Step C. Save each answer

One file per tool and topic, written straight after the answer: `data/answers/<tool>/<field>/<key>/p<n>.json`

`<tool>`: `chatgpt-paid`, `chatgpt-free`, `claude`, `gemini`, `perplexity`, `google-ai-mode`, `google-ai-overviews`, `scholar-labs`, `scopus-ai`, `wos-assistant`.

```json
{
  "prompt_id": "10.1186_s41239-026-00625-6-p1",
  "tool": "claude",
  "plan": "paid",
  "model_shown": "model name as shown on the screen",
  "settings": "web search on, memory off",
  "asked_at": "2026-12-27T14:05:00+02:00",
  "question": "the exact text sent",
  "conversation_url": "",
  "status": "ok",
  "answer": "the full answer, exactly as shown",
  "papers": [
    {"rank": 1, "title": "...", "authors": "...", "year": 2024, "journal": "...", "url": "...", "doi": ""}
  ],
  "notes": ""
}
```

- `status`: `ok`, `no_papers` (it answered without papers) or `failed` (limit, error; say why in `notes`).
- `papers`: only what the tool wrote, in its order. Leave a field empty if the tool did not give it; do not correct it or fill it in.
- Never change a saved answer. A file that exists with `ok` or `no_papers` is done, so a stopped run continues where it left off.
- This repository is public: leave `conversation_url` empty if the link shows personal details, and keep account names out of `notes`.

## Step D. Check and compare (later)

DOIs, whether each paper exists, its open-access status, and the comparison with the papers the authors cited (`ground_truth` in `prompts.json`) go in `data/results/`, never in the answer files.
