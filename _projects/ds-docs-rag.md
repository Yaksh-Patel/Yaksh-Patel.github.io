---
layout: project
title: "Docs Q&A with sources"
date: 2026-12-29
featured: false
weight: 8
description: "Ask a data science question and get a short answer from the scikit-learn, LightGBM and MLflow docs, with its sources, or a plain “I can't find that”. Runs on a laptop with open models, and is measured on 180 new questions."
github: "https://github.com/Yaksh-Patel/ds-docs-rag"
demo: ""
paper: ""
status: "Working · runs locally"
ai_assisted: true
role: "Ideation, product decisions, architecture calls, review loop"
built_with: "Claude Code"
writeup_url: "/blog/2026/12/29/llm-app-01-search/"
writeup_label: "Read the 4-part write-up"
metrics:
  - { value: "76%", label: "answers good, with search" }
  - { value: "13%", label: "the same model with no search" }
  - { value: "180", label: "new questions" }
metrics_note: "All four set-ups marked together, by AI. No person has checked the questions or the marks."
card_result: { value: "77%", label: "of answers good on 180 new questions (AI-marked)" }
card_image: /assets/images/projects/docs-qa-card-light.jpg
card_image_dark: /assets/images/projects/docs-qa-card-dark.jpg
card_image_alt: "The chat page: a question about LightGBM overfitting on a small dataset, and the start of an answer as a list of settings with a numbered citation after each."
shots:
  - src: /assets/images/projects/docs-qa-chat-light.jpg
    dark: /assets/images/projects/docs-qa-chat-dark.jpg
    width: 1200
    height: 1565
    phone: /assets/images/projects/docs-qa-chat-phone-light.jpg
    phone_dark: /assets/images/projects/docs-qa-chat-phone-dark.jpg
    phone_width: 780
    phone_height: 1880
    alt: "The chat page. A question about LightGBM overfitting on a small dataset, an answer as a list of settings with a numbered citation after each, and under it the start of what the search found."
    caption: "The chat page, running on my laptop. Each number opens the passage behind it."
platform: "Python · Ollama · Qwen 3.5 · BM25 · Embeddings · MCP"
tags: [Python, LLM, RAG, Evaluation, Prompt Injection, MCP, Ollama, AI-Assisted]
---

## The idea

Ask a language model about a LightGBM setting and it will answer from memory, right or wrong, in
the same confident tone. This assistant looks the answer up first. It reads the scikit-learn,
LightGBM and MLflow documentation, my own data science pipeline series and
[ML Atlas](https://yaksh-patel.github.io/ml-guide/), my guide to the ideas behind machine learning: 3,118 sections, about
590,000 words. Each answer cites the sections it used. If they don't hold the answer, it should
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
3,404 vectors are few enough to compare one by one.

## Results

**On 180 new questions, 139 answers were good: 77%, with a 95% interval of 71 to 83.** "Good" means fully correct, or a refusal when
there is nothing to find. The interval is the range the true rate could sit in: with this few questions, anywhere from 71% to 83%.
Claude models wrote the questions and marked the answers, without seeing which system gave them.
**No person has checked the questions or the marks.**

| Questions | How many | Used for |
|---|---|---|
| New questions | 180: 150 with an answer in the sources, 30 without | the scores on this page, once |
| The first test, docs only | 83: 67 with, 16 without | most scores in the four posts |
| Setting-up questions for the first test | 41: 33 with, 8 without | choosing settings |
| Practice questions | 134, all with an answer, from earlier groups | deciding whether a search change reaches the 180 |

**Against three other set-ups.** To compare it with them, all four were marked together in a second blind round. There the
assistant got 136 of 180 (76%), because three close calls went the other way. The range in brackets is the 95% interval.

{% include test-label.html test="new" %}

| System, marked together | Good, of 180 | Typical time |
|---|---|---|
| 9B model from memory | 13% (8&nbsp;to&nbsp;18) | 4.1 s |
| Search + 4B model | 68% (62&nbsp;to&nbsp;75) | 5.5 s |
| **Search + 9B model** (the assistant) | **76%** (69&nbsp;to&nbsp;82) | 9.6 s |
| Agent, 9B model | 64% (58&nbsp;to&nbsp;71) | 10.2 s |

<details class="more-block" markdown="1">
<summary>Earlier test: 83 questions, docs only</summary>

Before this I ran a smaller test, without ML Atlas. The four posts explain the method with it, so its numbers are the ones you will
mostly meet there. Settings were chosen on 41 other questions. The docs answer 67 of the 83 and can't answer the other 16.
**Don't compare its scores with the ones above:** the questions and the sources were both different.

{% include test-label.html test="first" %}

| System | Good, of 83 | Typical time |
|---|---|---|
| 9B model from memory | 14% (7&nbsp;to&nbsp;23) | 3.9 s |
| Search + 4B model | 66% (55&nbsp;to&nbsp;76) | 5.3 s |
| **Search + 9B model** | **73%** (64&nbsp;to&nbsp;82) | 9.8 s |
| Agent, 9B model | 59% (48&nbsp;to&nbsp;70) | 10.5 s |

**A second marking was stricter.** Later I had 48 of the "Search + 9B model" answers marked again by AI, blind. Five that
had counted as good no longer did and none went the other way, which would make that score 67% instead of 73%. That is
still inside the interval. The other systems were not marked again, so the table keeps the first marks for all of them.

</details>

## What I learned

- **Search fails first.** On the new questions, when the right section was in the prompt the answer was good
  on 111 of 129. When it wasn't, on 1 of 21. The first test showed the same: 44 of 51 against 2 of 16. People describe a symptom; the docs use
  the feature's name.
- **Fine-tuning the search model worked, but didn't earn a place.** By meaning alone it put the right section first for 85 of 134
  practice questions, up from 69. Combined with keywords, the full search improved by too little to go on to the new questions. It took about 11 hours on
  the laptop, 9 of them training four versions. [Part 1]({{ '/blog/2026/12/29/llm-app-01-search/#two-later-attempts-names-and-fine-tuning' | relative_url }}) has the scores and times, and [Fine-tuning the search model](https://github.com/Yaksh-Patel/ds-docs-rag/blob/main/docs/fine-tuning.md) tells the whole story.
- **Rewriting the question gave no clear gain** in the first test. Turning it into the docs' words before searching
  found the right section for 79% of the 67 questions with an answer, up from 72%. The interval, -3
  to 18 points, includes zero, so the search stayed as it was and the answers above don't use it.
- **The agent did worse than one plain search,** by 11 points on the new questions (interval 3 to 18) and 14 in the first test
  (4 to 27). It chose its own search words, almost never searched twice, and more often made something up when the sources had no answer.
- **A small local judge was too generous.** Of 72 answers from the first test, it passed 10 that two separate markers,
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
16 GB of memory, and the [full guide](https://github.com/Yaksh-Patel/ds-docs-rag/blob/main/docs/install.md) has every step.

**Or use it from an AI app.** A small MCP server lets apps such as Claude Code search the same docs and answer with their own model.
It needs only the 0.6 GB search model, and it can only read. This way is not fully local: your question and the passages go to the company
behind the app, and the scores above don't apply. I tried it in Claude Code; the
[set-ups for Gemini CLI and Codex CLI](https://github.com/Yaksh-Patel/ds-docs-rag/blob/main/docs/mcp.md) are not tested.

## Read more

- [The whole project](https://github.com/Yaksh-Patel/ds-docs-rag/blob/main/docs/project.md), from start to finish in plain words
- [Fine-tuning the search model](https://github.com/Yaksh-Patel/ds-docs-rag/blob/main/docs/fine-tuning.md): what was trained, and why it isn't used
- [Part 1: Search, the part that fails first]({{ '/blog/2026/12/29/llm-app-01-search/' | relative_url }})
- [Part 2: Grounded answers, with sources or a refusal]({{ '/blog/2026/12/29/llm-app-02-grounded-answers/' | relative_url }})
- [Part 3: Evaluation, and the judge that was too generous]({{ '/blog/2026/12/29/llm-app-03-evaluation/' | relative_url }})
- [Part 4: An agent, prompt injection and what it costs]({{ '/blog/2026/12/29/llm-app-04-agent-injection-cost/' | relative_url }})
- [All the steps on one sheet]({{ '/blog/llm-sheet/' | relative_url }}), with tools and cloud services

The code, the test questions and every saved answer are in the
[repository](https://github.com/Yaksh-Patel/ds-docs-rag).
