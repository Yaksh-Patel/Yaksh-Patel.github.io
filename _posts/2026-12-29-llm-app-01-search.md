---
title: "Part 1: Search, the part that fails first"
date: 2026-12-29
categories: [ml-systems]
tags: [llm-apps, rag, search, evaluation]
series: llm-app
part: 1
read_time: 17
excerpt: "A question-answering assistant over data science docs, built on a laptop with open models and measured on held-back questions. Four parts, starting with search."
card_include: diagram-llm1-flow.html   # sketch thumbnail on the post card
card_viewbox: "0 150 880 440"           # the two searches and the box that combines them
---

This series builds one small LLM app and measures every piece of it. The app answers data
science questions from real documentation, says where each fact came from, and refuses
when the docs don't hold the answer. This first part introduces it, shows the results in
one table, and then covers the piece that decides most of those results: search. You need
basic Python and nothing else. You leave able to build a search over your own documents,
score it, and say why it misses when it does.

**Updated 31 December 2026:** added [results on 180 new questions](#the-new-test-180-questions) and [two later attempts to improve the search](#two-later-attempts-names-and-fine-tuning),
one of them a fine-tuned model. Both are together near the end, under [Added later](#divider-added-later). The rest of the series explains the first test, on 83 questions about the docs.

<aside class="in-short" aria-label="In short" markdown="1">

**In short** (first test, 83 questions, unless a line says otherwise)

- Search turned 14% good answers into 73%. [The results](#the-results-in-one-glance)
- With the right section in the prompt, 44 of 51 answers were fully right. Without it, 2 of 16. [The results](#the-results-in-one-glance)
- Keywords and meaning together found the right section for 72% of questions, keywords alone for 58%. [Search results](#search-results)
- Two rerankers gave [no clear gain](#rerankers). Neither did rewriting the question: 72% to 79%, interval on the gain -3 to 18 points. [Rewriting](#rewriting-the-question-before-searching)
- **New questions, 180:** 77% good, interval 71 to 83. It can't be compared with the 73%. [The new questions](#the-new-test-180-questions)
- AI wrote the questions and marked the answers. **No person has checked either.**

</aside>

{% include llm-groups.html %}

<details class="toc" markdown="1">
<summary>On this page</summary>

* toc
{:toc}

</details>

## The series in brief
{: #divider-the-series-in-brief .divider}

## What the assistant is

A large language model (LLM) answers from what it remembers of its training text. Ask it
about a setting in a library and it may be right, out of date, or confidently wrong, and
you can't tell which. **Retrieval-augmented generation** (RAG) is the usual repair: search
your own documents first, paste the best passages into the prompt, and tell the model to
answer only from them.

The documents here are the scikit-learn 1.10, LightGBM 4.7 and MLflow 3.19 documentation,
plus my own [13-part data science pipeline series]({{ '/blog/2026/12/28/ds-pipeline-01-the-map/' | relative_url }}):
2,359 sections, about 390,000 words. (The assistant now also searches [ML Atlas](https://yaksh-patel.github.io/ml-guide/), my guide to the
ideas behind machine learning. The first test was without it.) Everything runs on one laptop with open models served
by [Ollama](https://ollama.com), at no cost: an embedding model for search
(Qwen3-Embedding 0.6B) and an answer model (Qwen 3.5, in a 9B and a 4B size; the B counts
billions of parameters). No cloud service, hosted model or vector database was used: all
of those are **not run** here.

The four parts are search (this one),
[grounded answers]({{ '/blog/2026/12/29/llm-app-02-grounded-answers/' | relative_url }}),
[evaluation]({{ '/blog/2026/12/29/llm-app-03-evaluation/' | relative_url }}), and
[an agent, prompt injection and cost]({{ '/blog/2026/12/29/llm-app-04-agent-injection-cost/' | relative_url }}).
The code and every result file are in the
[ds-docs-rag repository](https://github.com/Yaksh-Patel/ds-docs-rag).

Before building one, settle two things: who asks and about what, and what a wrong answer costs them. Here the user
is someone in the middle of data science work, and a confident wrong setting can waste a day. So the assistant should rather
refuse than guess, and it should show its sources.

## One question, one answer

A real test question, and what the assistant returned in 8.4 seconds:

> **Q.** At scoring time one input column isn't available, and LightGBM refuses to predict
> because the width is different. Can I make it go ahead, and is that safe?
>
> **A.** Yes, you can make LightGBM proceed by setting `predict_disable_shape_check` to
> `true`, but this is dangerous because you might get incorrect predictions [4]. By
> default, if the number of features in the prediction data differs from the training
> data, a fatal error will be raised [4].

The `[4]` points at the fourth passage that search returned. Notice what the user did not
say: the parameter's name. They described a symptom. That gap between the user's words and
the docs' words is where this part ends up.

## The results in one glance

This is the **first test**, on the docs without ML Atlas. There are 124 questions. I used 41 of them, the **setting-up** questions (often called a dev set), to choose settings. The other 83, the **first test**
questions, were held back for the final scores: 67 that the docs can answer
and 16 that sound as if they belong but have no answer in the docs. "Good" means a fully
correct answer, or a refusal when there is nothing to find.

{% include test-label.html test="first" %}

| System | Good, of 83 (95% interval) | Median time |
|---|---|---|
| 9B model from memory, no search | 14% (7 to 23) | 3.9 s |
| Search + 4B model | 66% (55 to 76) | 5.3 s |
| **Search + 9B model** | **73%** (64 to 82) | 9.8 s |
| Agent: 9B model deciding its own searches | 59% (48 to 70) | 10.5 s |

The **95% interval** is the range the true score plausibly sits in, given that 83
questions is a small sample. Larger AI models (Claude) wrote the
questions and marked the answers, blind to which system wrote each one. **No person has
checked the marks.** Part 3 is about how far that can be trusted.

Search turned 14% into 73%. But look inside the 73%. On the 67 answerable questions, when
the right section was among the five passages in the prompt (51 questions), the 9B model
was fully right on 44 and wrong on none; the rest were partly right or refused. When it was missing (16 questions), the model
was fully right on 2, partly right on 3, wrong on 6, and refused 5. The model is rarely the problem. Search
is.

Two days later came 180 **new questions**, over more sources: 77% good. They have [their own section](#the-new-test-180-questions) near the end.

<figure class="sketch sketch--wide">
  {% include test-label.html test="first-67" %}
  <div class="sketch-frame">{% include diagram-llm1-flow.html %}</div>
  <figcaption>The whole of this part on one sheet: two searches, one combined list, and what happens to the answer when the right section is or isn't in it.</figcaption>
</figure>

## Search, step by step
{: #divider-search-step-by-step .divider}

## From documents to sections to chunks

A model can't read 390,000 words per question, so the docs are cut into pieces and only
the best few are sent. There are two levels of piece, and keeping them apart matters.

A **section** is the text under one heading, with a stable id and a link to the live
page, such as `lightgbm/Parameters#feature_pre_filter`. The test questions name the
sections that answer them. They never change.

A **chunk** is what gets searched and pasted into the prompt. Chunks are cut from
sections, and how you cut is a choice you will want to change. Because the answer key
points at sections, I can change the cutting and still score every version against the
same key. If your answer key points at chunk ids, every re-cut throws it away.

## Three ways to cut

Chunks should be small enough that five fit in a prompt and big enough to hold a whole
thought. I tried three cuts, all aiming at 220 words:

- **By section.** Each chunk stays inside one section. Long sections are split at
  paragraph breaks, and the heading path is written on top of each chunk.
- **Packed.** The same, but small neighbouring sections on a page share a chunk until it
  is full.
- **Fixed.** Run the page together and cut every 220 words, with 40 words repeated between
  neighbours so a sentence cut in half survives whole in one of them. It ignores structure.

<figure class="sketch sketch--wide">
  {% include test-label.html test="first-67" %}
  <div class="sketch-frame">{% include diagram-llm1-cuts.html %}</div>
  <figcaption>The three cuts on one example page, with each one's measured search score on the right.</figcaption>
</figure>

The fixed cut in code:

```python
WORDS, OVERLAP = 220, 40

for n, i in enumerate(range(0, max(1, len(stream) - OVERLAP), WORDS - OVERLAP)):
    part = stream[i : i + WORDS]        # stream: every word of the page, tagged with its section
```

Each fixed chunk remembers which sections it holds a fair piece of, which is how a chunk
that ignores headings can still be scored against a key made of sections. Fixed cutting
gave 2,261 chunks.

## Keyword search: BM25

**BM25** is the classic keyword method. It scores a chunk by the words it shares with the
question, with three corrections. Rare words count more than common ones, so `bagging_freq`
outweighs "set". Repeats of a word help less and less. Long chunks are marked down, since
they contain more words by chance.

Its strength is exact names. If the user types `predict_disable_shape_check`, BM25 finds
it and nothing else. Its weakness is the reverse: it cannot match "minimum leaf size" to
`min_data_in_leaf`. I used the [bm25s](https://github.com/xhluca/bm25s) library;
on these chunks it answered a question in about 0.1 milliseconds.

## Search by meaning: embeddings

An **embedding model** turns a text into a list of numbers, a vector, so that texts with
similar meaning get vectors pointing in similar directions. Here each chunk becomes 1,024
numbers. Embed the question the same way, and the best chunks are those whose vectors
point most nearly the same way as the question's. That closeness is **cosine similarity**;
if every vector is scaled to length 1, it is a plain dot product. [ML Atlas: Tokenization
& Embeddings](https://yaksh-patel.github.io/ml-guide/#tokenization) has the detail.

This can match a symptom to a passage that shares no word with it. It is weaker on exact
names and rare identifiers, which the model may never have seen.

One practical detail: read the model card. [Qwen3-Embedding](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B)
expects the question, not the documents, to carry a one-line instruction saying what the
search is for.

## Combining the two by rank

The two methods fail on different questions, so use both. The catch is that their scores
are on different scales: a BM25 score of 14 and a cosine of 0.61 can't be added.
**Reciprocal rank fusion** (RRF) sidesteps that by using only positions. Each list gives a
chunk 1 / (60 + its rank), and the scores are added:

```python
RRF_K = 60

def fuse(self, keyword_qs, vector_qs, k, depth=50):
    score = {}
    lists = [self.keyword(q, depth) for q in keyword_qs] + [self.vector(q, depth) for q in vector_qs]
    for ranked in lists:
        for rank, i in enumerate(ranked):
            score[i] = score.get(i, 0) + 1 / (RRF_K + rank + 1)
    return sorted(score, key=score.get, reverse=True)[:k]
```

A chunk that both methods rank fairly high beats one that a single method ranks first.
The 60 is the constant from the [paper that introduced RRF](https://plg.uwaterloo.ca/~gvcormac/cormacksigir09-rrf.pdf);
I did not tune it. Search that combines keywords and meaning is usually called **hybrid search**.

## No vector database

A vector database exists to find near neighbours among millions of vectors without
comparing against every one. This project has 2,261 vectors, 9.3 MB in memory. Comparing
the question against all of them is one line:

```python
def vector(self, q, k):
    return [int(i) for i in np.argsort(-(self.vectors @ self.query_vector(q)))[:k]]
```

The whole search took about 25 milliseconds per question, including embedding the
question. A vector database would add a service to run and nothing else, so it is
**not run** here. The picture changes with millions of chunks, frequent updates, or
filters by user and date; [ML Atlas: Vector Databases](https://yaksh-patel.github.io/ml-guide/#vectordb)
covers the indexes that make that fast.

## How a search is scored

For each first-test question the key lists the sections that answer it. A search **hits** if one
of them comes back. (A question that needs two sections together needs both.) The score is
the share of questions hit. Only the 67 first-test questions with an answer count: the other 16
have nothing to find.

The usual version is "hit in the top 5". That is unfair when chunk sizes differ: five
large chunks hold more text than five small ones, so bigger chunks win by taking more room
in the prompt. So I fixed the
budget in words instead: walk down the results until 1,000 words are used, about four full chunks, and ask whether the right section is in there.

```python
def within(found, words):
    out, used = [], 0
    for c in found:
        used += len(c["text"].split())
        if used > words:
            break
        out.append(c)
    return out
```

The two counts differ a little. For the search I chose, the top five chunks hold the right section for 76% of the questions, and
the 1,000-word budget for 72%.

To compare two setups I use a **paired** comparison: for each question, did A hit and did
B hit, then the average difference, with an interval from resampling the questions. Both
setups faced the same questions, so the easy and hard ones cancel. If that interval
includes zero, I say "no clear difference". Part 3 walks through the arithmetic.

One caution about how these numbers were made. Settings were chosen on the 33 setting-up
questions with an answer. All the setups were also scored on the test questions once
before the answer key was completed, a step
[Part 3]({{ '/blog/2026/12/29/llm-app-03-evaluation/' | relative_url }}) describes; the choice itself used the setting-up questions only.

## Search results

<figure class="sketch sketch--wide">
  {% include test-label.html test="first-67" %}
  <div class="sketch-frame">{% include diagram-llm1-results.html %}</div>
  <figcaption>Share of the 67 answerable first-test questions with the right section inside 1,000 words of results.</figcaption>
</figure>

On fixed chunks, right section inside 1,000 words, the 67 first-test questions with an answer:

{% include test-label.html test="first-67" %}

| Search | Hit (95% interval) | First result right |
|---|---|---|
| Keywords only | 58% (46 to 70) | 33% |
| Meaning only | 70% (60 to 81) | 51% |
| Both, combined by rank | 72% (61 to 82) | 55% |

Paired, combining both beat keywords alone by 13 points (interval 3 to 25). Against
meaning alone the gap was 1.5 points (interval -7.5 to 12): no clear difference.

The cut made no clear difference. With both searches combined: by section 76%, packed 73%,
fixed 72%. Fixed against by-section was 4.5 points lower, interval -13.4 to 4.5.
I had picked fixed because it scored best on the setting-up questions (79% of 33, against 67%
for the other two). On the first test it came last of the three, by a margin that could be chance.
That is what choosing on 33 questions looks like.

More room helps, at a price. The chosen search hit 64% within 500 words, 72% within
1,000, 79% within 1,500 and 84% within 2,000. Every extra word is read by the answer
model on every question.

## Rerankers

A **reranker** is a second, slower model that reads the question and each candidate chunk
together and re-orders the top 30. Because it reads the pair jointly (a cross-encoder),
it should judge relevance better than comparing two separately made vectors.
I tried two small open ones on the packed chunks, where the search without one hit 73%:

{% include test-label.html test="first-67" %}

| Setup | Hit, of 67 | Time per question |
|---|---|---|
| Both searches, no reranker | 73% | 25 ms |
| + [MiniLM cross-encoder](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2) | 69% | 141 ms |
| + [BGE reranker base](https://huggingface.co/BAAI/bge-reranker-base) | 70% | 667 ms |

Rerankers didn't help. Paired with the same search without one, MiniLM was 4.5 points lower (interval -15 to 4.5) and BGE
3 points lower (-13 to 7.5). Both intervals include zero, so there is no clear difference. What is certain is the
cost: about 6 and 27 times the search time. Larger, newer or hosted rerankers are **not run**.

## Why search fails

Sixteen of 67 questions did not have the right section in the top five. Reading them, one
cause keeps returning: users describe a symptom or a goal, and docs are filed under the
name of a feature.

**The user never says the name.** "I want to train on the log of house price but have
predict() hand back pounds without me remembering to undo it. What does sklearn offer?"
The answer is [`TransformedTargetRegressor`](https://scikit-learn.org/1.10/modules/compose.html#transforming-target-in-regression).
The question shares almost no words with that section, and my own posts took four of the five places, though only one of those passages was about log targets. The model answered that the sources only
describe undoing the log yourself: faithful to what it was shown, wrong about scikit-learn.

**The answer is there, in other words.** "I switched boosting to rf and training just
errors out straight away. What else do I have to set?" The [LightGBM FAQ](https://lightgbm.readthedocs.io/en/v4.7.0/FAQ.html)
has a 29-word entry titled "I tried to use Random Forest mode, and LightGBM crashes!".
"rf" against "Random Forest", "errors out" against "crashes". Search returned the long
parameters page instead, where `rf` appears as an option.

**The right page, the wrong neighbour.** "I'm searching over the minimum leaf size but
reusing the same LightGBM Dataset object, and some columns never get used." The answer is
the `feature_pre_filter` parameter. The LightGBM parameters page is one long list, and
search returned the chunk holding `min_data_in_leaf`, which is the minimum leaf size but not
the answer. The right entry sat in another chunk of the same page.

None of these is fixed by a bigger answer model. All three are a vocabulary gap.

## Rewriting the question before searching

If the gap is vocabulary, close it before searching: ask a small model to rewrite the
user's question into the docs' words, then search with that.

**The rules came first.** I wrote them into the script before seeing any score. Try
variants on the 33 setting-up questions and choose one by the same measure as before, right
section inside 1,000 words. Score that one variant on the 67 first-test questions, once. Call it
"clearly better" only if the paired 95% interval, new minus current, lies above zero.
Otherwise the current search stays.

**Eighteen variants.** Three prompts: list the *terms* the docs would use; rewrite the
question as a section *heading*; or write the *passage* of documentation that would answer
it, a trick known as [HyDE](https://arxiv.org/abs/2212.10496). Three ways to use the
rewrite: alone, alongside the original question, or for the keyword search only. Two
models, 4B and 9B. Alongside the question means four ranked lists go into the same `fuse`
function: keywords and meaning for the question, and the same for the rewrite.

```python
MODES = {
    "alone": lambda q, r: ([r], [r]),
    "with the question": lambda q, r: ([q, r], [q, r]),
    "for keywords only": lambda q, r: ([r], [q]),
}
found = ix.fuse(*MODES[mode](question, rewrite), 30)
```

**On the setting-up questions,** the current search hit 79% of 33. Seven of the 18 variants scored higher and
11 scored lower. Using the rewrite alone never beat the current search, in any of its six
versions: the rewrite loses detail the question had. The rule picked "heading, with the
question, 9B" at 88%: 9 points up, interval 0 to 21, three questions gained and none lost.

**On the first test, once,** 67 questions:

{% include test-label.html test="first-67" %}

| Measure | Current | With the rewrite |
|---|---|---|
| Right section in 1,000 words | 72% | 79% |
| Right section in the top 5 | 76% | 81% |
| First result right | 55% | 52% |

The main measure rose by 7.5 points, with a paired interval of -3 to 18. Nine questions
were gained and four lost. Top five: interval -6 to 13. First result: interval -12 to 6.
Every interval includes zero. By the rule set beforehand this is **not clearly better**,
so the current search stays, and the answers in the rest of this series come from the
search without the rewrite. The 9B answers with the rewrite are **not run**, so I can't
say what it would do to answer quality. It also costs a model call: a median of 0.76
seconds per question, against 25 milliseconds for the search itself.

Nine gained against four lost is the pattern you would hope for,
and it is also a pattern that 67 questions can produce by chance. More questions would
settle it: the interval narrows as the test set grows.

The rewrites themselves teach more than the score. When it works, it names the thing:

> "Predicted price must never go down as floor area goes up. How do I force that in LightGBM..."
> became **"LightGBM monotonic constraints for regression"**. Missed before, found after.

When it fails, it guesses a name, and guesses wrong:

> The log-of-house-price question became **"sklearn Pipeline with RegressorTransformer for
> currency conversion"**. scikit-learn has no such class, and the question was not about converting currency. Still missed.
>
> A question about rebuilding last year's training tables, which names no library, became
> **"LightGBM duplicate key handling and MLflow model registry versioning"**. Found before, lost after.

A small model rewriting into "the docs' words" only knows those words if it already knows
the docs. Where it does, it bridges the gap. Where it doesn't, it invents a confident
heading and pulls the search towards it. The `feature_pre_filter` question was gained; the
random forest one was not.

One limit on any late comparison like this. The answer key was completed by reading what
the earlier methods returned, so a new method could return a valid section nobody had
read, and be marked a miss. For the questions the new search missed, its top five held 42
sections no earlier method had returned near the top. A reader that did not know the
method (an AI model, not a person) judged that none of them answered the question. The
result stands.

## Added later (31 December)
{: #divider-added-later .divider}

## The 180 new questions
{: #the-new-test-180-questions}

Two days after the first test I ran a second one on **new questions**, with ML Atlas added to the sources: 150 that the sources can answer and 30 that they
can't. **139 of the 180 answers were good: 77%, interval 71 to 83.** To compare systems, all four were then marked together in a second blind round:

{% include test-label.html test="new" %}

| System, marked together | Good, of 180 (95% interval) | Median time |
|---|---|---|
| 9B model from memory, no search | 13% (8 to 18) | 4.1 s |
| Search + 4B model | 68% (62 to 75) | 5.5 s |
| **Search + 9B model** | **76%** (69 to 82) | 9.6 s |
| Agent: 9B model deciding its own searches | 64% (58 to 71) | 10.2 s |

The assistant got 139 of 180 in the first marking, 136 when all four systems were marked together; I quote 77% for the assistant and use 76% only in comparisons. Three close calls went the other way in the second round. The order of the four systems is the same as in the first test.
**Don't read 73% against 77% as an improvement:** the questions and the sources both changed.

Search still decides it. The right section was in the prompt for 129 of the 150 questions. The answer was good on 111 of those 129, and on 1 of the other 21.

## Two later attempts: names, and fine-tuning

Rewriting works on the question. I also tried two changes to the passages and the search model, now with ML Atlas included. This time there were two gates. First came 134
**practice** questions, the earlier ones that have an answer: 33 setting-up, 67 from the first test and 34 of the 39 written from ML Atlas. The other 5 of those have no answer.
Only then came the 150 new questions with an answer, once. The measure is
the right section in the top five.

{% include test-label.html text="Practice questions, 134, and new questions, the 150 of 180 with an answer · docs and ML Atlas" %}

| Search | Practice questions, of 134 | New questions, of 150 |
|---|---|---|
| Current | 111 | 129 |
| Tool, page and section names added to each passage | 116 | 131 |
| Those names, and a fine-tuned search model | 113 | not run |

**Names on passages** aim at the "wrong neighbour" problem: a passage cut from a long page no longer says which page it came from. On the 150 new questions the gain
was 1.3 points, interval -3.3 to 6.0. Not clearly better, so the current search stays.

**Fine-tuning** means training the embedding model a little further on your own text. The 9B model wrote two questions for each of 2,021 passages, and
3,709 were kept: 3,347 to learn from and 362 to choose between versions. I trained four, with a small add-on to the model (LoRA) instead of changing all of it:

{% include test-label.html text="Training questions · the 362 for tuning, kept back to choose between versions" %}

| Version | Training time | Score on the 362 |
|---|---|---|
| Untrained | | 0.611 |
| Learning rate 2e-5, plain | 1 h 35 min | 0.730 |
| Learning rate 1e-4, plain | 1 h 35 min | 0.759 |
| Learning rate 2e-5, hard negatives | 2 h 49 min | 0.747 |
| **Learning rate 1e-4, hard negatives** | 2 h 48 min | **0.782** |

The score is 1 / rank of the right passage, averaged: 1 means always first. A **hard negative** is a wrong passage given on purpose, usually from the same page, so the
model has to learn fine differences. The whole job took about 11 hours on the laptop: 1.5 to write the questions, 9 to train.

The training worked. Searching by meaning alone, the best version put the right section first for 85 of the 134 practice questions, up from 69. But the assistant sends
five passages and mixes in keyword results. There most of that gain disappeared: 113, when it needed 121 to go on to the new questions.
The bar was 5 more than names alone, which found 116. So with the fine-tuned model the full search found fewer than names alone did.
The rule had been written down first, so it stopped there.

What I'd take from it: measure a new search model inside the whole search, because that is where it will run.

## Wrapping up
{: #divider-wrapping-up .divider}

## Mistakes I'd watch for

- **Blaming the model first.** Check whether the right passage was in the prompt before changing the prompt or the model.
- **Pointing the answer key at chunks.** Point it at sections, so that re-cutting doesn't cost you the key.
- **Comparing chunk sizes by "top 5".** Larger chunks get more room. Fix the budget in words or tokens.
- **Adding the scores of two search methods.** The scales differ. Combine by rank.
- **Assuming a reranker helps.** Mine added 6 to 27 times the search time for no clear gain.
- **Reading a 7-point gain on 67 questions as a result.** Look at the paired interval, and fix the rule before the test.
- **Writing test questions in the docs' own words.** Real users don't, and your search will look better than it is.

## Checklist

- Documents are split into sections with stable ids and links; the answer key names sections.
- Keyword and meaning search were each scored alone before being combined.
- The two lists are combined by rank.
- The search score uses a fixed budget of words, and only questions that have an answer.
- Settings were chosen on setting-up questions; the test was scored once.
- Every comparison is paired and comes with an interval.
- The misses were read, one by one, and sorted by cause.
- Any fix was tested under a rule written before the result was seen.

## Go deeper

- [ML Atlas: RAG & Retrieval](https://yaksh-patel.github.io/ml-guide/#rag) and [RAG Pipeline, Step by Step](https://yaksh-patel.github.io/ml-guide/#ragflow): my own notes on the whole flow.
- [ML Atlas: Vector Databases](https://yaksh-patel.github.io/ml-guide/#vectordb): the indexes you need once brute force stops being enough.
- [Robertson and Zaragoza, The Probabilistic Relevance Framework: BM25 and Beyond](https://www.staff.city.ac.uk/~sbrp622/papers/foundations_bm25_review.pdf): where BM25's three corrections come from.
- [Cormack, Clarke and Büttcher, Reciprocal Rank Fusion](https://plg.uwaterloo.ca/~gvcormac/cormacksigir09-rrf.pdf): two pages, and the source of the 60.
- [Qwen3 Embedding paper](https://arxiv.org/abs/2506.05176): how the embedding and reranking models were trained, and why queries carry an instruction.
- [Sentence Transformers: cross-encoders](https://sbert.net/docs/cross_encoder/usage/usage.html): how rerankers are used and how they differ from embedding models.
- [Gao et al., Precise Zero-Shot Dense Retrieval without Relevance Labels](https://arxiv.org/abs/2212.10496): the HyDE paper behind the "passage" rewrite.

The search code is `src/docrag/search.py`, `chunks.py`, `evaluate.py` and `rewrite.py` in the
[repository](https://github.com/Yaksh-Patel/ds-docs-rag), and every rewrite is in `results/rewrites_test.jsonl`, word for word.
