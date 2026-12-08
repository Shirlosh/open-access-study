# Tools tested, their models and training cutoffs

Checked on **3 December 2026**. Check again on the day the questions are run, and write down the exact model version each tool used.

**Article cutoff: 1 August 2026.** We use only articles first published on or after this date. The latest training cutoff of any tested model is June 2026; starting in August leaves one extra month as a safety margin, because a little data from just after a stated cutoff can still reach a model.

## Application, model and cutoff

|Application|Type|Model behind it|Model family (overlap)|Training cutoff|How sure|
|-|-|-|-|-|-|
|ChatGPT (paid)|AI chatbot|GPT-6.2 Sol (chat version)|**OpenAI GPT**|about 1 June 2026|medium (third-party sources)|
|ChatGPT (free)|AI chatbot|GPT-5.6 Luna|**OpenAI GPT**|about 16 Feb 2026|medium (third-party sources)|
|Scopus AI|Search tool|OpenAI ChatGPT on Microsoft Azure (version not stated)|**OpenAI GPT**, same family as ChatGPT|not published|high for the vendor (Elsevier), version unknown|
|Claude|AI chatbot|Claude Opus 5.5|**Anthropic Claude**|June 2026|high (Anthropic docs)|
|Google Gemini|AI chatbot|Gemini 4 / Gemini 3.x|**Google Gemini**|about March 2026|low (sources disagree)|
|Google Search, AI Mode|Search tool|Gemini 3.5 Flash|**Google Gemini**, same family as Gemini|about early 2026|high for the model (Google, May 2026), cutoff unknown|
|Google Search, AI Overviews|Search tool|Gemini 3|**Google Gemini**, same family as Gemini|about Jan 2025|high for the model (Google, Jan 2026)|
|Google Scholar Labs|Search tool|not stated (probably Gemini)|**Google Gemini?**|not published|low (inferred by reviewers)|
|Perplexity|AI chatbot with search|Sonar (built on Meta Llama); paid users can also choose GPT or Claude models|**Meta Llama** (own); can overlap with OpenAI / Claude|no official date|low; **confirm the tool name**|
|Web of Science Research Assistant|Search tool|not stated; Clarivate picks a model per feature on its own private-cloud AI platform|unknown|not published|low|

## Overlaps in short

* **OpenAI GPT:** ChatGPT and Scopus AI.
* **Google Gemini:** Gemini, Google Search (AI Mode and AI Overviews), and probably Google Scholar Labs.
* **Anthropic Claude:** Claude only (Perplexity paid users may also pick it).
* **Unknown:** Web of Science Research Assistant.

Why it matters: two tools with the same model can still give different results, because each searches a different index (the web, Scopus, Google Scholar). If they agree, the model may be the cause; if they differ, the index or the wrapper around the model is. This connects to the question of whether the result depends on the model or on the tool around it.

## Two kinds of tools

* **AI chatbots** (ChatGPT, Claude, Gemini, Perplexity) answer from training and, when search is on, from the live web. The training cutoff matters.
* **Search tools** (Google Search, Scholar Labs, Scopus AI, Web of Science) search their own live index. The LLM only reads the question and summarises results. The training cutoff matters little.

## 

## Sources

* [Claude Opus 5.5 overview (Anthropic)](https://platform.claude.com/docs/en/models/opus-5-5/overview)
* [How up to date is Claude's training data (Claude Help Center)](https://support.claude.com/en/articles/8114494-how-up-to-date-is-claude-s-training-data)
* [LLM Knowledge Cutoff Dates, Nov 2026 (otterly.ai)](https://otterly.ai/blog/knowledge-cutoff/)
* [ChatGPT Knowledge Cutoff, Oct 2026 (RankScope)](https://rankscope.ai/blog/chatgpt-knowledge-cutoff)
* [Knowledge Cutoff Dates of 130+ Models (gradually.ai)](https://www.gradually.ai/en/ai-glossary/knowledge-cutoff-date/)
* [Gemini Knowledge Cutoff (aiknowledgecutoff.com)](https://aiknowledgecutoff.com/google)
* [Perplexity Sonar (OpenRouter)](https://openrouter.ai/perplexity/sonar)
* [Perplexity API changelog](https://docs.perplexity.ai/changelog/changelog.md)
* [A new era for AI Search, I/O 2026 (Google)](https://blog.google/products-and-platforms/products/search/search-io-2026/)
* [Gemini 3 is now Google's default model for AI Overviews (Engadget)](https://www.engadget.com/ai/gemini-3-is-now-googles-default-model-for-ai-overviews-170000302.html)
* [Google Scholar Labs (Google blog)](https://blog.google/outreach-initiatives/education/google-scholar-labs/)
* [Scholar Labs early review (Aaron Tay)](https://aarontay.substack.com/p/scholar-labs-early-review-google)
* [Scopus AI (Elsevier)](https://www.elsevier.com/products/scopus/scopus-ai)
* [What is Scopus AI (Elsevier support)](https://www.elsevier.support/scopus/answer/what-is-scopus-ai)
* [Web of Science Research Assistant and responsible AI (Clarivate)](https://clarivate.com/academia-government/blog/web-of-science-research-assistant-elevates-discovery-with-responsible-ai/)
* [Introducing the Clarivate Academic AI Platform (Clarivate)](https://clarivate.com/academia-government/blog/introducing-the-clarivate-academic-ai-platform/)

