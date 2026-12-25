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
Define "bad"  →  Build the data  →  Hold out time  →  Screen features
                                                            │
                                                            ▼
Monitor  ←  Deploy, prove parity  ←  Set strategy  ←  Tune, reduce, re-tune
```

## 1. Decide what "bad" means

Everything downstream depends on the target, so it gets evidence rather than a habit.

- **How late is bad?** Roll rates show how often accounts at each stage of delinquency recover.
  I look for the first stage where most of them don't.
- **How long to watch?** Vintage curves show how long a group of loans takes to reveal its
  eventual losses. A longer window catches more of them, but leaves older and fewer loans to learn
  from.

Changing the target later invalidates every step after it.

## 2. Build the data as it was on the day

Each application is joined to its outcome and to the bureau data **available at the moment of the
decision**. Two things go wrong most often:

- **Missed joins.** I print match counts after every pass, because a poor match rate is a biased
  sample that doesn't announce itself.
- **Leaks from the future.** A column that holds today's balance or status already knows how the
  loan turned out.

Bureau fields also use special codes for "no record". Those are recoded before any ratio is
calculated from them.

## 3. Hold out time, not random rows

The most recent loans are set aside by origination date and used only to test. A random split
flatters a credit model: the same borrower can land on both sides of it, and it never asks the real
question, which is how the model does on loans made *after* it was built.

## 4. Screen, then reduce

Bureau data offers far more attributes than a model should use.

1. Drop fields that are mostly empty.
2. Check each one's information value and its bad rate by decile. An unusually strong field is
   checked for leakage before it is celebrated.
3. Tune on the full set, then remove the weakest features in steps **with the parameters fixed**.
4. Pick the point where dropping more starts to cost performance on the held-out period, and
   re-tune there.

Re-tuning inside the loop hides the answer: a drop could come from the features or from the new
parameters.

## 5. Compare it with what it replaces

A model is only useful if it beats the score already in use. I compare the two on every split side
by side, with lift by decile and how each ranks the accounts they disagree on, weighted by
**dollars as well as counts**. A large gap between training and the held-out period is a finding,
not a footnote.

## 6. Turn a score into a decision

A probability doesn't approve anyone. Score bands, expected loss and price turn it into a policy,
and that is where the people accountable for the portfolio need to understand and challenge it.

## 7. Prove the deployed model is the same model

The code that serves a model is rarely the code that trained it. Before go-live, I send the same
applications through both paths and check that the scores match. Encoders are fitted once, saved
and reused, because refitting them silently changes what each category means.

After that comes monitoring: whether the incoming population still looks like the training data,
and whether the score still ranks risk.

## What I've learned

- Time leakage is the easiest way to build a model that looks excellent and isn't.
- Most of the effort belongs before the first model is trained, in the target and the joins.
- A feature nobody can explain is hard to defend, even when it is predictive.
