---
title: "Part 3: Evaluation, and the judge that was too generous"
date: 2026-12-29
categories: [ml-systems]
tags: [llm-apps, evaluation, llm-as-judge, rag]
series: llm-app
part: 3
series_child: true
read_time: 17
excerpt: "How the test questions, the answer key and the marks were made, how to read a gap between two systems, and what happened when I checked the model that marks the answers."
---

The assistant from [Part 1]({{ '/blog/2026/12/29/llm-app-01-search/' | relative_url }}) answers data science
questions from documentation, with sources or a refusal. Parts 1 and 2 quoted scores for it. This part is about
where those scores come from: who wrote the questions, how the answer key was completed, who marked the answers,
and how much a gap between two systems can be trusted. It ends with the check that changed the results table:
the small local model I had planned to use as the marker turned out to pass answers it should have failed.

One thing first, because everything below rests on it. Larger AI models (Claude) wrote the questions and marked
the answers. **No person has checked the marks.** Where I write "marker", read "a larger AI model".

**Updated 31 December 2026:** added [a second test on 180 new questions](#a-second-test-180-new-questions). Everything before that section describes the first test, on 83 questions about the docs.

<aside class="in-short" aria-label="In short" markdown="1">

**In short** (first test, 83 questions, unless a line says otherwise)

- The small local judge passed 10 of 68 answers that both markers had failed. [Checking the judge](#checking-the-judge)
- Its agreement with the markers was a kappa of 0.65 and 0.60. Theirs with each other was 0.89. [Checking the judge](#checking-the-judge)
- It would have hidden the agent's weakness: 4.8 points behind plain search under the judge, 14.5 under the markers. [What the table would have said](#what-the-table-would-have-said)
- The 9B and 4B models look tied on separate intervals. Question by question the gap is 7.2 points, interval 1.2 to 13.3. [Paired comparisons](#intervals-and-paired-comparisons)
- **New questions, 180:** 139 good, 77%, interval 71 to 83. [A second test](#a-second-test-180-new-questions)
- The markers are AI models too. **No person has checked the questions or the marks.** [The limits](#the-limits)

</aside>

<details class="toc" markdown="1">
<summary>On this page</summary>

* toc
{:toc}

</details>

## Writing the test questions

A test set for a question-answering system is a list of questions, each with what a right answer must say and
where in the documents it is found. Mine has 124. One line looks like this:

```json
{"id": "skl-23", "type": "why",
 "q": "My SVC with probability=True predicts \"fraud\" for a case where its own predict_proba says 0.42. Is that a bug?",
 "gold": ["scikit-learn/modules/svm#scores-and-probabilities"],
 "answer": "No, it is a known inconsistency. The probabilities come from Platt scaling fitted by a separate cross-validation, ...",
 "must_have": ["it is a known inconsistency, not a bug",
               "probabilities come from Platt scaling, a separate fit on the scores",
               "use decision_function if probabilities are not required"]}
```

`gold` lists the sections that answer it, which is what search is scored against. `must_have` lists the facts a
correct answer has to state, which is what the answer is marked against. Short required facts matter more than the
reference answer: they turn "is this roughly right?" into two or three checks a marker can make one at a time.

The rule that shaped the set most is in the brief the question writers followed: *ask like a person at work, not
like the docs*. Don't reuse the section's title or its distinctive phrases; describe the symptom or the goal. A
question that copies the docs' wording is easy for any search, and a test made of them would tell me keyword search
is nearly perfect. Real users don't know the name of the feature they need, and
[Part 1]({{ '/blog/2026/12/29/llm-app-01-search/' | relative_url }}) shows that this is exactly where search fails.

### Questions with no answer

Of the 124, 24 are unanswerable: they sound as if they belong, but no section in the docs answers them. For example:

> With sklearn autologging on, if I don't set anything, how many of my grid search candidates get their own child run?

The docs describe the feature and show an example value, and never state the default. The right behaviour is to say
so. An assistant that is only tested on questions that have an answer is never punished for making one up, and
making one up is the failure users forgive least.

For these questions "good" has a different meaning: the assistant refused, or pointed out what is missing, and
invented nothing.

## Dev and test

The questions were split once, at random within each source and kind of question, with a third set aside for tuning: 41 **setting-up** questions (the dev set) for choosing settings
and 83 **first test** questions for reporting, the same idea as validation and test sets for any model
([ML Atlas: Cross-Validation](https://yaksh-patel.github.io/ml-guide/#crossval)). Of the 83, 67 have an answer in the docs and 16 don't.

The search settings show why the two sets are kept apart. On the 33 setting-up questions with an answer, the setup I chose (fixed chunks, keywords
plus meaning) found the right section 79% of the time. That was the best of ten setups: three cuts and one variant without headings, different kinds of search, and
two rerankers. On the 67 first-test questions it scored
72%, and four other setups scored higher there, though none by a clear margin: every paired interval includes zero. The best of ten on a small set is partly
the luckiest of ten.

One admission. All ten search setups were scored on the test questions once, before the answer key was completed
by the pooling step below. The choice of setup used the setting-up questions only, but I had seen test numbers for search
by then. The answer models were run on test once.

## Completing the answer key by pooling

Whoever writes a question finds one or two sections that answer it. In 2,359 sections there are often more: the
same fact in a tutorial, an FAQ and a parameter list. If the key lists only one of them, a search that returns
another is marked as a miss when it was right.

The standard fix comes from search research and is called **pooling**. Run every search method you have, collect
the top results of each for every question, shuffle them, and have a reviewer read each candidate against the
question without knowing which method found it. Anything that answers the question joins the key.

Here the reviewers (again larger AI models) read 1,884 candidates. That added 18 sections to the key. It also
found 15 questions that needed correcting, because they were ambiguous, too narrow, or had a weak reference
answer.

Pooling has a known bias: only sections that some pooled method returned were ever read. A new search method that
finds a right section nobody pooled is marked wrong. So when
Part 1 tests a new one, the sections nobody had read were read blind before its score was believed.

## Two marks: correct and supported

Each answer gets two separate marks, because they fail separately.

- **Correct**: does it agree with the reference and state every required fact? Three levels: correct, partial
  (on the right track, misses a required fact or adds something that contradicts the reference), wrong.
- **Supported**: do the sources the model was shown state every claim that matters? A true claim that isn't in
  the sources is unsupported. This is often called faithfulness or groundedness.

One mark would hide which half failed. For search plus the 9B model on the 67 answerable first-test questions, 46
answers were fully correct. Of the 61 it answered rather than refused, 56 were marked supported. Those two numbers
are not the same answers: 5 were wrong yet supported, each claim really in a source, the answer still not what
was asked. And 2 were correct yet unsupported: right, but not from the sources, so most likely from the model's
memory. [Part 2]({{ '/blog/2026/12/29/llm-app-02-grounded-answers/' | relative_url }}) shows three answers of this kind.

The headline number combines the first mark with refusals:

```python
def good(q: dict, j: dict) -> bool:
    """Right answer when the docs have one; a refusal or a correction when they don't."""
    if q["type"] == "unanswerable":
        return j["behaviour"] in ("refused", "ok")
    return j.get("correct") == "correct"
```

Partial counts as not good. A refusal in the fixed sentence is detected by code. Everything else, including a refusal in other words, was marked blind: the marker saw the question, the reference, the
required facts, the answer and its sources, and not which system wrote it.

## Intervals and paired comparisons

Search plus the 9B model was good on 61 of the 83 first-test questions, 73.5%. A different 83 questions would have given a
different number. A **95% interval** says how different: a range that would contain the long-run score about 95
times in 100 if the test were repeated with fresh questions.

I get it by **bootstrapping**, which needs no formula. Draw 83 questions from the 83 with replacement, so some
appear twice and some not at all, and take the score. Repeat 5,000 times. The middle 95% of those scores is the
interval.

```python
def boot(x, n=5000, seed=0) -> list[float]:
    """95% interval for a mean, by resampling the questions."""
    x = np.asarray(x, float)
    m = x[np.random.default_rng(seed).integers(0, len(x), (n, len(x)))].mean(1)
    return [round(float(v), 3) for v in np.percentile(m, [2.5, 97.5])]
```

For 73.5% it gives 64% to 82%, eighteen points wide.

Now compare two systems. The 4B model with the same search scored 66.3%, interval 55% to 76%. The two intervals
overlap for most of their length, which looks like a tie. It is the wrong comparison. Both models answered the
*same* questions, and most of the luck in a score is which questions you drew, which the two share. So take the
difference question by question and bootstrap that:

```python
def paired(a: dict[str, bool], b: dict[str, bool]) -> dict:
    """a minus b on the same questions, with a 95% interval from resampling the questions."""
    ids = sorted(a.keys() & b.keys())
    d = np.array([float(a[i]) - float(b[i]) for i in ids])
    return {"n": len(ids), "diff": round(float(d.mean()), 3), "ci": boot(d)}
```

<figure class="sketch sketch--wide">
  {% include test-label.html test="first" %}
  <div class="sketch-frame">{% include diagram-llm3-paired.html %}</div>
  <figcaption>The 9B and 4B models on the same 83 first-test questions. Separate intervals overlap; the interval on the question-by-question gap does not reach zero.</figcaption>
</figure>

On 54 questions both were good and on 21 neither was. Those 75 contribute zero to the difference whichever way
they are resampled. Only 8 questions separate the models: 7 where only the 9B was good, 1 where only the 4B was.
The paired difference is 7.2 points, interval 1.2 to 13.3. It excludes zero, so the larger model is better here,
by an amount that could be anything from tiny to useful.

The same method gives the other comparisons in the series, all on the first test:

{% include test-label.html test="first" %}

| Comparison | Difference | 95% interval |
|---|---|---|
| Search + 9B, against 9B from memory | +59.0 points | 47.0 to 69.9 |
| Search + 9B, against search + 4B | +7.2 points | 1.2 to 13.3 |
| Agent, against search + 9B | −14.5 points | −26.5 to −3.6 |

When an interval includes zero, the honest words are "no clear difference". That is what happened with the two
rerankers in Part 1: they didn't help, and the data can't say they did harm. More on the statistics in
[ML Atlas: Statistics & Inference](https://yaksh-patel.github.io/ml-guide/#stats).

## The local judge

There were 360 answers: four systems on 83 questions, and two of them on 14 extra tasks from Part 4. Even without the
refusals that leaves 298 to mark. That is slow, so the usual move is to let a model do it: an **LLM judge**. I set one up to run
locally: Gemma 4 (`gemma4:e4b` in Ollama), chosen from a different model family than the Qwen models that write
the answers, since a model can favour text that sounds like its own. It gets one prompt per mark and must give a
reason before the verdict:

```python
CORRECT = """You mark answers to technical questions. Compare the ANSWER with the REFERENCE.
"correct": it answers the question and states every required fact, in any wording. Extra true detail is fine.
"partial": it is on the right track but misses a required fact, or adds something that contradicts the reference.
"wrong": it gives a different answer, contradicts the reference, or doesn't answer.
Judge only against the reference and the required facts. Don't reward length or confidence."""
```

The output is forced into a fixed JSON shape, temperature is 0, and "supported" is a second call with the sources
in place of the reference.

## Checking the judge

A judge is a model making predictions, and it needs its own test. I took 72 answers from the test runs: 26 from
search plus 9B, 22 from search plus 4B, 12 from the model answering from memory and 12 from the agent. All 72 are
real answers to questions that have an answer; refusals and unanswerable questions are not in the sample.

Two larger AI models then marked all 72 separately, by the same written rules. Neither saw the judge's marks, the
other's marks, or which system wrote an answer. I call them marker A and marker B. They are a stronger second
opinion, not the truth, and neither is a person.

First, do the two markers agree with each other? On fully correct or not, they agreed on 68 of 72 answers, 94%.
Raw agreement flatters, though: two markers who each said "correct" at random half the time would agree on 50%.
**Cohen's kappa** removes that:

```
kappa = (agreement − agreement expected by chance) / (1 − agreement expected by chance)
```

Zero means no better than chance and 1 means perfect agreement. Chance agreement comes from how often each says
yes. Take the judge against marker A. The judge said correct on 50 of 72 and A on 40 of 72, so by chance they would
both say yes on 50/72 × 40/72 = 0.386 of answers and both say no on 22/72 × 32/72 = 0.136, together 0.522. They
actually agreed on 60 of 72, or 0.833. Kappa is (0.833 − 0.522) / (1 − 0.522) = 0.65.

{% include test-label.html text="The first test · 72 of its answers, marked by the judge and both markers · docs only" %}

| Pair, on "fully correct" | Agree | Kappa |
|---|---|---|
| Marker A and marker B | 94% | 0.89 |
| Judge and marker A | 83% | 0.65 |
| Judge and marker B | 81% | 0.60 |

The markers agree with each other far more than the judge agrees with either. And the judge's disagreements nearly all lean one way.

<figure class="sketch sketch--wide">
  {% include test-label.html text="The first test · 72 of its answers, marked by the judge and both markers · docs only" %}
  <div class="sketch-frame">{% include diagram-llm3-judge.html %}</div>
  <figcaption>The 72 answers in the judge check. Red: the ten answers the local judge passed and both markers failed.</figcaption>
</figure>

On the 68 answers where both markers gave the same verdict, the judge passed 10 that both had failed and failed 1
that both had passed. It marked 69% of the 72 fully correct, against 56% and 53% for the markers.

Reading the ten shows how. One question asked how much the error fell when the fare was used as an input, and why
that wasn't a real improvement. A required fact was "MAE went from 4.05 to 2.06 minutes". The model answering
from memory wrote:

> Including the fare as an input initially reduced the error significantly because it provided a strong linear correlation with trip time. ...

There is no number anywhere in that answer. The judge's reason:

> The provided answer correctly states that MAE fell from 4.05 to 2.06 minutes and that the improvement was due to leakage ...

It restated the required fact and credited the answer with it. Several of the ten look like this: the answer
covers the topic and one of two required facts, and the judge's reason asserts the missing one. A small judge
matches topics well and checks details badly, and partial answers are where that costs most.

## What the table would have said

Here is the share of good answers on the first test, as the judge marked them and as the blind markers did.

{% include test-label.html test="first" %}

| System | Judge | Blind markers |
|---|---|---|
| 9B from memory | 32.5% | 14.5% |
| Search + 4B | 73.5% | 66.3% |
| Search + 9B | 78.3% | 73.5% |
| Agent (9B) | 73.5% | 59.0% |

Every system looks better under the judge, and not by the same amount. The best system gains 4.8 points. The
model with no search gains 18, more than doubling: fluent answers from memory that miss the facts are just what
the judge lets through.

The conclusion that changes is the one about the agent. Under the blind marks the agent is 14.5 points below one
plain search, with an interval that excludes zero. Under the judge the gap is 4.8 points, the agent ties the 4B model, and the agent and plain search differ on 24 questions, split 14 to 10, close to a coin toss. I would have written that an
agent costs nothing in quality. So the published table does not use the judge.

## Too strict on supported

On the second mark the judge erred the other way. 60 of the 72 answers came with sources. The markers each called
82% of them supported and agreed with each other on 58 of 60. The judge called 67% supported. Where both markers
agreed, it said unsupported on 13 answers both called supported, and supported on 4 both called unsupported. Its
kappa with the two markers together was 0.24, with 71% raw agreement.

Checking support means holding five chunks of documentation in mind and finding each claim in them, which is
harder than comparing an answer with three listed facts. The lesson is that a judge has no single quality.
The same model was too generous on one mark and too strict on the other, and each mark needs its own check.

## What to do instead

- **Check the judge before using it.** Have a sample marked independently, two markers if you can, and compare. Report
  kappa and the two error counts separately: passed what it should fail, failed what it should pass.
- **If it fails the check, don't publish its numbers.** I used the blind marks from the larger models for every
  score in this series.
- **Keep a judge for what it can do.** Its fails were reliable: of the 22 answers it failed among the 68, both
  markers failed 21. An answer it fails is worth reading first.
- **Make the mark smaller.** One required fact per call, with the sentence that states it quoted back, would have
  caught the fare example. Not run.
- **Use a stronger judge, checked the same way.** Not run: larger models marked the answers here, but were never
  tested as the judge. Evaluation libraries such as [Ragas, with its faithfulness score](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/faithfulness/)
  package the same idea of claim-by-claim support checks: not run.
- **Have people mark a sample.** Not run, and the largest gap in this project.

## A second test: 180 new questions

By the end, the 83 first-test questions had been scored many times and I had read their misses closely. Fixes chosen that way look better on those questions than they
really are. So before trying [new search ideas]({{ '/blog/2026/12/29/llm-app-01-search/#two-later-attempts-names-and-fine-tuning' | relative_url }}), I had a fresh set made.

- **180 questions, over the docs and ML Atlas:** 150 with an answer and 30 without.
- **Two different Claude models checked every one.** A question stayed only if both passed it.
- **Locked, then used once.** They were saved before any search was run on them, and so was the rule for choosing a winner.

It helps to keep the groups apart, because each number in this series belongs to one of them:

| Group | How many | Used for |
|---|---|---|
| Setting-up questions | 41 | choosing the settings |
| **The first test, docs only** | 83 | the first results |
| Questions about ML Atlas | 39 | deciding whether to add ML Atlas |
| Practice questions | 134 | trying search ideas; the earlier questions that have an answer: 33 setting-up, 67 first test and 34 of the 39 from ML Atlas (the other 5 have none) |
| Training questions | 3,347, and 362 for tuning | fine-tuning the search model |
| **New questions** | **180** | the final scores, once |

**The result: 139 of 180 good, 77%, interval 71 to 83.** Next I wanted to compare the 4B model, the agent and the model from memory. Marks from different rounds shouldn't
be compared, so I mixed all four systems' answers and had them marked again, blind. The 9B answers got 139 of 180 in the first marking, 136 when all four systems were marked together; I quote 77% for the assistant and use 76% only in comparisons. Three close calls went from good to
not good. The differences below all come from that one round.

{% include test-label.html test="new" %}

| Comparison, new questions | Difference | 95% interval |
|---|---|---|
| Search + 9B, against 9B from memory | +62.8 points | 54.4 to 70.6 |
| Search + 9B, against search + 4B | +7.2 points | 1.1 to 12.8 |
| Agent, against search + 9B | −11.1 points | −18.3 to −3.3 |

All three point the same way as in the first test. The interval on the best system's score shrank from eighteen points to twelve.

## The limits

- **No person marked anything.** The question writers, the pooling reviewers and the markers were all larger AI
  models from one family. They can share blind spots, and their 94% agreement with each other shows consistency,
  not correctness.
- **The check covers 72 answers.** For those, the scores use marker A's marks. The other 226 marked answers had
  one marker each. The check also says nothing
  about how the judge handles unanswerable questions, since none were sampled.
- **A second marking was stricter.** Later I had 48 of the search plus 9B answers marked again by AI, blind. Five that
  had counted as good no longer did and none went the other way: 56 of 83, 67%, instead of 73%. That is still inside the
  interval. The other systems were not marked again, so the tables here keep the first marks for all of them.
- **Both tests are small.** The interval on the best system's score is eighteen points wide on 83 questions, and twelve on 180.
- **Search was scored on test before pooling**, as said above.
- **One run.** Temperature 0 and one seed; I did not measure run-to-run variation.

## Mistakes I'd watch for

- Writing questions in the docs' own words. Search looks excellent and the test says nothing about real users.
- No unanswerable questions, so inventing an answer is never punished.
- Tuning and reporting on the same questions. The best of ten setups on the setting-up questions was not the best on the first test.
- Comparing two systems by whether their separate intervals overlap, when they answered the same questions.
- Saying "better" when the paired interval includes zero.
- Believing a judge because its prompt is careful. Mine was, and it passed 10 answers of 68 that two markers failed.
- Calling AI marks a human check.

## Checklist

- Questions written in a user's words, each with gold sections and one to three required facts.
- A dev set for choices, a test set reported once; say so if you looked early.
- Answer key completed by pooling, with reviewers blind to the method.
- Correct and supported marked separately and blind; refusals detected by code.
- A 95% interval on every score, and a paired interval on every comparison.
- Any judge model checked against independent marks, per mark, with kappa and both error counts.
- Who wrote the questions and who marked the answers stated plainly.

## Go deeper

- [ds-docs-rag](https://github.com/Yaksh-Patel/ds-docs-rag): the questions, the marking rules, both markers' marks
  for the 72 answers and `results/judge_check.json`.
- [scikit-learn: cohen_kappa_score](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.cohen_kappa_score.html):
  the same statistic in one call, with a weighted version for ordered marks.
- [SciPy: bootstrap](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html): intervals
  by resampling, including a paired option.
- [Judging LLM-as-a-Judge](https://arxiv.org/abs/2306.05685): the paper that measured judge models against people
  and named their biases.
- [ML Atlas: Evaluation Metrics](https://yaksh-patel.github.io/ml-guide/#metrics) and
  [ML Atlas: RAG & Retrieval](https://yaksh-patel.github.io/ml-guide/#rag) for the measures behind the search scores.
- [Part 4]({{ '/blog/2026/12/29/llm-app-04-agent-injection-cost/' | relative_url }}) uses these marks to compare
  the agent with one plain search.
