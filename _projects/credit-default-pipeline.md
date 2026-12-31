---
layout: project
title: "How I Build Credit Risk Models"
date: 2026-12-25
featured: true
weight: 1
description: "The sequence I follow to take a credit risk model from raw bureau data to a live decision: choosing the target, holding out time, cutting features, and proving the deployed model scores the same as the notebook."
github: ""
demo: ""
paper: ""
status: "Method write-up"
platform: "Python · SQL · XGBoost · Hyperopt"
role: ""
tags: [Python, SQL, XGBoost, Credit Risk, Model Validation]
---

This is a method, not a case study. It describes how I work in general, so there are no company
details or results here.

```
Define "bad"
      ↓
Build the data
      ↓
Hold out time
      ↓
Screen features
      ↓
Tune, reduce, re-tune
      ↓
Set strategy
      ↓
Deploy, prove parity
      ↓
Monitor
```

Parity means the same input gives the same score, in the notebook and live.

## 1. Decide what "bad" means

Everything downstream depends on the target, so it gets evidence rather than a habit.

- **How late is bad?** Roll rates show how often accounts at each stage of delinquency recover.
  I look for the first stage where most of them don't.
- **How long to watch?** Vintage curves show how long a group of loans takes to reveal its
  eventual losses. A longer window catches more of them, but leaves older and fewer loans to learn
  from.

Changing the target later invalidates every step after it.

**Shown on public data:** how a target is chosen for New York taxi trips, and the choices inside it, in [Part 2 of my pipeline series]({{ '/blog/2026/12/28/ds-pipeline-02-framing-and-setup/#defining-the-target' | relative_url }}).
{: .shown-on}

## 2. Build the data as it was on the day

Each application is joined to its outcome and to the bureau data **available at the moment of the
decision**. Two things go wrong most often:

- **Missed joins.** I print match counts after every pass, because a poor match rate is a biased
  sample that doesn't announce itself.
- **Leaks from the future.** A column that holds today's balance or status already knows how the
  loan turned out.

Bureau fields also use special codes for "no record". Those are recoded before any ratio is
calculated from them.

**Shown on public data:** joining each row only to what was known at the time, in [Part 3]({{ '/blog/2026/12/28/ds-pipeline-03-raw-data/#point-in-time-correctness' | relative_url }}).
{: .shown-on}

## 3. Hold out time, not random rows

The most recent loans are set aside by origination date and used only to test. A random split
flatters a credit model: the same borrower can land on both sides of it, and it never asks the real
question, which is how the model does on loans made *after* it was built.

**Shown on public data:** a random split promised a miss of 3.80 minutes; on the real next month it was 4.13. [Part 4]({{ '/blog/2026/12/28/ds-pipeline-04-eda-preprocessing/#split-before-you-look' | relative_url }}).
{: .shown-on}

## 4. Screen, then reduce

Bureau data offers far more attributes than a model should use.

1. Drop fields that are mostly empty.
2. Check each one's information value (how well a field separates good from bad) and its bad rate by decile. An unusually strong field is
   checked for leakage before it is celebrated.
3. Tune on the full set, then remove the weakest features in steps **with the parameters fixed**.
4. Pick the point where dropping more starts to cost performance on the held-out period, and
   re-tune there.

Re-tuning inside the loop hides the answer: a drop could come from the features or from the new
parameters.

**Shown on public data:** I planted ten columns of pure noise, and three common importance scores kept all ten. [Part 5]({{ '/blog/2026/12/28/ds-pipeline-05-features/#ten-planted-noise-columns' | relative_url }}).
{: .shown-on}

## 5. Compare it with what it replaces

A model is only useful if it beats the score already in use. I compare the two on every split side
by side, with lift by decile and how each ranks the accounts they disagree on, weighted by
**dollars as well as counts**. A large gap between training and the held-out period is a finding,
not a footnote.

**Shown on public data:** a new model against the one in use, with a gate that blocks it when one group gets worse, in [Part 12]({{ '/blog/2026/12/28/ds-pipeline-12-cicd/#the-gate-champion-against-challenger' | relative_url }}).
{: .shown-on}

## 6. Turn a score into a decision

A probability doesn't approve anyone. Score bands, expected loss and price turn it into a policy,
and that is where the people accountable for the portfolio need to understand and challenge it.

**Shown on public data:** picking a cut from what each mistake costs, with example prices, in [Part 7]({{ '/blog/2026/12/28/ds-pipeline-07-classification/#choosing-the-threshold' | relative_url }}).
{: .shown-on}

## 7. Prove the deployed model is the same model

The code that serves a model is rarely the code that trained it. Before go-live, I send the same
applications through both paths and check that the scores match. Encoders are fitted once, saved
and reused, because refitting them silently changes what each category means.

After that comes monitoring: whether the incoming population still looks like the training data,
and whether the score still ranks risk.

**Shown on public data:** a model file that carries its own features, so training and the service agree, in [Part 10]({{ '/blog/2026/12/28/ds-pipeline-10-packaging/#ship-the-features-with-the-model' | relative_url }}), and watching a model after release, in [Part 13]({{ '/blog/2026/12/28/ds-pipeline-13-monitoring/#how-the-model-really-did' | relative_url }}).
{: .shown-on}

## What I've learned

- Time leakage is the easiest way to build a model that looks excellent and isn't.
- Most of the effort belongs before the first model is trained, in the target and the joins.
- A feature nobody can explain is hard to defend, even when it is predictive.
