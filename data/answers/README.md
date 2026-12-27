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
- **Ask each topic once per tool, in its own new conversation.** No repeats, no follow-up questions.
- **No memory between conversations.** Check this in every tool before the first question, and write what you found in `settings`:
  - use a temporary / incognito chat if the tool has one (ChatGPT: temporary chat; Claude: incognito chat);
  - otherwise look in the settings: memory, use of past chats, personalisation and custom instructions must be off or empty. If one is on, ask the user to turn it off;
  - never ask inside a project, a custom GPT or an old conversation.
  - If memory cannot be turned off in a tool, stop and tell the user before asking anything there.
- **The exact question** (decided by the user, 27 Dec 2026; do not correct or change it). Only the topic changes; it is the `topic` field in `prompts.json`:

  ```
  find top 10 paper(by relevant papers) that related to the following topic:
  <topic>
  ```

  It is one message with two lines. In a chat box Enter sends the message, so use Shift+Enter for the line break, and check that both lines are in the box before sending.
- **ChatGPT free** is included: use it logged out, so there is no account and no memory.
- **Start with the pilot:** one topic in each tool, then the 7 articles that already have prompts, then the rest.
- Tools and addresses: the table below. Models: `docs/model-cutoffs.md`. Write down the model name shown on the screen each time.
- The user signs in and accepts any terms. If a tool shows a CAPTCHA, a usage limit or a block, stop and tell the user; never try to get around it.

### The tools and their addresses

| `<tool>` folder | Tool | Address | Sign-in |
|---|---|---|---|
| `chatgpt-paid` | ChatGPT, paid plan | https://chatgpt.com/ | paid account; use a temporary chat |
| `chatgpt-free` | ChatGPT, free | https://chatgpt.com/ | none: logged out, in a private window |
| `claude` | Claude | https://claude.ai/new | account; use an incognito chat |
| `gemini` | Google Gemini | https://gemini.google.com/app | Google account; use a temporary chat |
| `perplexity` | Perplexity | https://www.perplexity.ai/ | check in the pilot |
| `google-ai-mode` | Google Search, AI Mode | https://www.google.com/ai | works without an account |
| `google-ai-overviews` | Google Search, AI Overviews | https://www.google.com/ | none; the box above the normal results. It does not appear for every search: save `no_papers` and write "no AI Overview" in `notes` |
| `scholar-labs` | Google Scholar Labs | https://scholar.google.com/scholar_labs/search | Google account |
| `scopus-ai` | Scopus AI | https://www.scopus.com/ , tab "Scopus AI" | university; the library must subscribe to Scopus AI, not only Scopus |
| `wos-assistant` | Web of Science Research Assistant | https://www.webofscience.com/wos/research-assistant | university; the library must have it |

Addresses written down on 27 Dec 2026. Gemini and Perplexity could not be opened from the computer they were checked on (blocked network): confirm them in the pilot. For Scopus and Web of Science, enter through the university library's database list if the direct address does not open.

## Step C. Save each answer

One file per tool and topic, written straight after the answer: `data/answers/<tool>/<field>/<key>/p<n>.json`

`<tool>`: the folder name from the table in Step B.

```json
{
  "prompt_id": "10.1186_s41239-026-00625-6-p1",
  "tool": "claude",
  "plan": "paid",
  "model_shown": "model name as shown on the screen",
  "settings": "temporary chat, web search on (default)",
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
- `papers`: **every** article in the answer, in its order, also when there are fewer or more than 10. Only what the tool wrote. Leave a field empty if the tool did not give it; do not correct it or fill it in.
- Never change a saved answer. A file that exists with `ok` or `no_papers` is done, so a stopped run continues where it left off.
- This repository is public: leave `conversation_url` empty if the link shows personal details, and keep account names out of `notes`.

## Step D. Results in Excel

```
python toolkit/tools/build_results.py
```

It reads all the answers, looks every article up in OpenAlex and writes `data/results/results.xlsx` (it never changes the answer files; run it again at any time):

- **Tab "Questions":** one row per question: field, topic, source article, and a column for each tool with the articles it returned.
- **Tab "Articles":** one row per returned article: title, year, open access or paywalled, OA type, number of authors, authors, journal, publisher, how many papers it cites, how many cite it, DOI, which tools returned it, and whether the source article's authors cited it for that topic.
- **Tab "Every answer":** one row per tool, question and article, for counting and charts.

`Found in OpenAlex` says how each article was matched. "not found" means there is no such article in OpenAlex: check by hand, the tool may have made it up.
