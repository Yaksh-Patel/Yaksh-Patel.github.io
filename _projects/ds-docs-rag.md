---
layout: project
title: "Docs Q&A with sources"
date: 2026-12-29
featured: false
weight: 8
description: "Ask a data science question and get a short answer from the scikit-learn, LightGBM and MLflow docs, with its sources, or a plain “I can't find that”. Runs on a laptop with open models, and is measured on 83 test questions."
github: "https://github.com/Yaksh-Patel/ds-docs-rag"
demo: ""
paper: ""
status: "Working · runs locally"
ai_assisted: true
role: "Ideation, product decisions, architecture calls, review loop"
built_with: "Claude Code"
platform: "Python · Ollama · Qwen 3.5 · BM25 · Embeddings · MCP"
tags: [Python, LLM, RAG, Evaluation, Prompt Injection, MCP, Ollama, AI-Assisted]
---

## The idea

Ask a language model about a LightGBM setting and it will answer from memory, right or wrong, in
the same confident tone. This assistant looks the answer up first. It reads the scikit-learn,
LightGBM and MLflow documentation, plus my own data science pipeline series: 2,359 sections, about
390,000 words. Each answer cites the sections it used. If they don't hold the answer, it should
say so.

Most of the work was measuring how often it is right.

## How it works

```
"Why did my ROC AUC move after
 I calibrated the model?"
      │
      ▼
Search          keywords + meaning,
      │         rankings combined
      ▼
Five passages   numbered, titled
      │
      ▼
Answer model    cite each fact,
      │         or refuse
      ▼
Citation check  does each [n] match
      │         a passage?
      ▼
Short answer + links to the docs
```

Everything runs on one laptop through Ollama, with no paid service. There is no vector database:
2,261 vectors are few enough to compare one by one.

## Results

There are 83 test questions; settings were chosen on 41 others. The docs answer 67 of the 83 and
can't answer the other 16. "Good" means fully correct, or a refusal when there is nothing to find. The range in brackets is the 95% interval: with this few questions, the true rate could
sit anywhere in it.

| System | Good | Typical time |
|---|---|---|
| 9B model from memory | 14% (7&nbsp;to&nbsp;23) | 3.9 s |
| Search + 4B model | 66% (55&nbsp;to&nbsp;76) | 5.3 s |
| **Search + 9B model** | **73%** (64&nbsp;to&nbsp;82) | 9.8 s |
| Agent, 9B model | 59% (48&nbsp;to&nbsp;70) | 10.5 s |

Larger AI models (Claude) wrote the questions and marked the answers, without seeing which system
gave them. **No person has checked the marks.**

**A second marking was stricter.** Later I had 48 of the "Search + 9B model" answers marked again by AI, blind. Five that
had counted as good no longer did and none went the other way, which would make that score 67% instead of 73%. That is
still inside the interval. The other systems were not marked again, so the table keeps the first marks for all of them.

## What I learned

- **Search fails first.** With a right section in the prompt, the 9B model got 44 of 51 questions
  fully right and none wrong. Without one, it got 2 of 16. People describe a symptom; the docs use
  the feature's name.
- **Rewriting the question gave no clear gain.** Turning it into the docs' words before searching
  found the right section for 79% of the 67 questions with an answer, up from 72%. The interval, -3
  to 18 points, includes zero, so the search stayed as it was and the answers above don't use it.
- **The agent did worse than one plain search,** by 14 points (interval 4 to 27). It chose its own
  search words, almost never searched twice, and handled fewer of the unanswerable questions.
- **A small local judge was too generous.** Of 72 answers, it passed 10 that two separate markers,
  both larger models, had failed. Its marks are not used in the table.
- **A rule in the prompt did not stop prompt injection.** The model obeyed 3 of 12 instructions
  planted in a document, and the same 3 with the rule taken out.
- **My own defence didn't either.** Rules that remove suspicious paragraphs cut successful attacks from 7 to 1 on the
  30 I tuned on, by a simple word check, but only from 15 to 13 on 48 I hadn't read. That could be chance, so by the rule I had set beforehand they stay off. Most
  of the attacks that worked looked like ordinary documentation, such as a false fact.
  [Part 4]({{ '/blog/2026/12/29/llm-app-04-agent-injection-cost/#four-defences-48-new-attacks' | relative_url }}) has all four defences.

## Not done

- **A check by a person.** Until then, treat the marks as one kind of model grading another.
- **Hosted models, cloud services and vector databases:** not run. The one-sheet names the usual
  choices, but none of them was tested here.
- **A live demo on this site.** The model needs a computer to run on, so there is nothing to click here. Every
  saved answer is in the repository.

## Try it

The repository comes with a small chat page that runs in your browser and on your own computer. It shows the
answer as it is written, and each citation opens the passage behind it. You need about 10 GB of disk and
16 GB of memory, and the [README](https://github.com/Yaksh-Patel/ds-docs-rag#run-it-on-your-computer) has every step.

**Or use it from an AI app.** A small MCP server lets apps such as Claude Code search the same docs and answer with their own model.
It needs only the 0.6 GB search model, and it can only read. This way is not fully local: your question and the passages go to the company
behind the app, and the scores above don't apply. I tried it in Claude Code; the
[set-ups for Gemini CLI and Codex CLI](https://github.com/Yaksh-Patel/ds-docs-rag#use-it-from-an-ai-app-mcp) are not tested.

## Read more

- [Part 1: Search, the part that fails first]({{ '/blog/2026/12/29/llm-app-01-search/' | relative_url }})
- [Part 2: Grounded answers, with sources or a refusal]({{ '/blog/2026/12/29/llm-app-02-grounded-answers/' | relative_url }})
- [Part 3: Evaluation, and the judge that was too generous]({{ '/blog/2026/12/29/llm-app-03-evaluation/' | relative_url }})
- [Part 4: An agent, prompt injection and what it costs]({{ '/blog/2026/12/29/llm-app-04-agent-injection-cost/' | relative_url }})
- [All the steps on one sheet]({{ '/blog/llm-sheet/' | relative_url }}), with tools and cloud services

The code, the test questions and every saved answer are in the
[repository](https://github.com/Yaksh-Patel/ds-docs-rag).
