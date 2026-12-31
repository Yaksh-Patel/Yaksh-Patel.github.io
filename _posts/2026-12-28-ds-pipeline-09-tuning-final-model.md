---
title: "Part 9: Tuning and the final model"
date: 2026-12-28
categories: [ml-systems]
tags: [data-science-pipeline, hyperparameter-tuning, optuna, explainability]
series: ds-pipeline
part: 9
series_child: true
read_time: 40
math: true
excerpt: "Grid, random, Hyperopt and Optuna on one budget, then a final model: compared, tested once, refitted, explained and signed off with a model card."
---

All three tracks meet here. You arrive with a model family that works and an honest
validation score: a regressor from [Part 6]({{ '/blog/2026/12/28/ds-pipeline-06-regression/' | relative_url }}),
a classifier from [Part 7]({{ '/blog/2026/12/28/ds-pipeline-07-classification/' | relative_url }}),
or groups from [Part 8]({{ '/blog/2026/12/28/ds-pipeline-08-unsupervised/' | relative_url }}).
You leave with one final model: its settings chosen by a search you can defend, its score
measured once on data nobody tuned on, its behaviour explained, and a page that says what
it is for. The example is the regression one, predicting how many minutes a New York taxi
trip will take at the moment of pickup. If you came from another track, the method is the
same and [I say where the details change](#if-you-came-from-the-classification-or-unsupervised-track).

<aside class="in-short" aria-label="In short" markdown="1">

**In short** (MAE in minutes)

- Route history was worth 1.46 minutes. Tuning after that was worth 0.20. [What tuning can and cannot buy](#what-tuning-can-and-cannot-buy)
- Any search bought 0.26 to 0.32. The best method over the worst bought 0.06 more. [What happened](#what-happened)
- With 200 validation trips the winning score flatters itself by 0.126. With 20,000 it is 0.001. [The winner's curse](#the-winners-curse)
- On May, used once: 4.40 tuned, 4.30 after refitting with one more month. [The test set, once](#the-test-set-once-and-the-refit)
- The average hides a lot: 3.73 on Manhattan pickups, 12.72 on the 303 Bronx ones. [Segments](#segments-the-model-card-and-sign-off)

</aside>

<details class="toc" markdown="1">
<summary>On this page</summary>

* toc
{:toc}

</details>

## What tuning can and cannot buy

A model has two kinds of numbers in it. **Parameters** are learned from data by the
training algorithm: the coefficients of a regression, the split points of a tree.
**Hyperparameters** are chosen by you before training starts, because the training
algorithm has no way to learn them: how many trees, how deep, how strong the penalty.
Training loss can't choose them, since it always prefers the more flexible setting. You
need data the model did not train on.

**Hyperparameter optimisation** (HPO, or just tuning) is the search for good values. Each
attempt is a **trial**: pick a configuration, train, score on validation data. The search
minimises or maximises that score, which is called the **objective**.

Before starting a search, know how much there is to win. Here is the taxi model at each
stage, as mean absolute error (MAE, the average miss in minutes). All rows train on
January to March 2024 and are scored on April, the validation month.

| Model | Validation MAE (min) |
|---|---|
| Always predict the overall median | 8.68 |
| Route median: this pair of zones' usual time | 4.97 |
| LightGBM, default settings, plain pickup columns | 5.56 |
| LightGBM, default settings, plus route history features | 4.10 |
| The same with 500 trees instead of the default 100 | 3.97 |
| LightGBM, tuned, plus route history features | 3.90 |

LightGBM is a gradient-boosting library: many decision trees, each correcting the ones before.
Out of the box on plain columns it lost to a lookup table of route medians. Adding the route
history was worth 1.46 minutes. Tuning after that was worth 0.20, and 0.13 of it could be had
just by growing more trees.

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds09-roads.html %}</div>
  <figcaption>Two orders of doing the same work, scored on April. Whatever you do first gets most of the credit, and the features-first road is lower at the halfway point.</figcaption>
</figure>

The order matters when you share out credit. Give the tuned settings to the model *without* route
history and it reaches 4.37: bigger trees can work out some of the routes for themselves. So
tuning partly makes up for missing features. But default settings with good features (4.10)
beat tuned settings without them, after a two-second fit and no search. Do the features first.

There is more to win there too. [Part 5]({{ '/blog/2026/12/28/ds-pipeline-05-features/' | relative_url }}) shows zone geometry taking the default model from
4.10 to 3.89, and the pace of traffic in the last hour taking it on to 3.80. Both help. The final model
leaves them out because one set of fourteen columns was fixed for the whole series, and last-hour
pace needs a live feed of finished trips. They are the obvious next improvement.
The note in Part 5 says [which columns are used from there on]({{ '/blog/2026/12/28/ds-pipeline-05-features/#used-from-here-on' | relative_url }}).

## Validation design comes first

A search is only as honest as the score it chases. Settle four things before the first
trial.

**What stays untouched.** The test set takes no part in tuning. Not as a tie-breaker, not
"just to see". For the taxi model that is May 2024, and no search in this post scores anything on it.

**How the validation data is cut.** It has to copy the way the model will be used.

| Your data | Validation for tuning |
|---|---|
| Plenty of rows, no time order | one fixed holdout, or 3 to 5 folds |
| Few rows (hundreds to a few thousand) | 5 to 10 folds, repeated with different shuffles |
| Rare classes | stratified folds, so each has positives |
| Several rows per person, shop or machine | grouped folds: a group never sits on both sides |
| Anything used on the future | train on the past, validate on a later block; rolling windows if you can afford them |

In **k-fold cross-validation** the training data is cut into $$k$$ parts, and each part
takes one turn as validation while the rest trains. It costs $$k$$ fits per trial and gives
a steadier score. Taxi trips are predicted forwards in time, and a month is 100,000 rows,
so I use one later month as a holdout.
[ML Atlas: Cross-Validation](https://yaksh-patel.github.io/ml-guide/#crossval) covers the variants.

**What is inside the loop.** Every step that learns from data gets fitted on the training
side of each split: imputers, scalers, encoders, feature selection, the route history.
Search over the whole pipeline, never over a matrix you prepared on all the rows. The one
shortcut that is safe with a single holdout: if a step has no hyperparameters being tuned,
fit it once on the training rows and reuse it for every trial. I do that below.

**How the score will be reported.** The best trial's validation score is too good to
publish, for a reason worth seeing in numbers.

### The winner's curse

Every validation score is the configuration's true quality plus some luck. Choose the best
of many and you partly choose the luckiest. The more trials and the smaller the validation
set, the bigger the illusion.

To measure it, I trained 60 random configurations, then pretended 500 times that I only
had $$n$$ validation trips: pick the winner on those $$n$$, then score that winner on all
the other April trips. "Claimed" is the winner's MAE on the $$n$$ trips that chose it, "on the rest" is
its MAE on the trips that didn't, and the flattery is the gap. Each figure is the average of the 500 goes.

| Validation trips | Claimed (min) | On the rest (min) | Flattery (min) |
|---|---|---|---|
| 200 | 4.756 | 4.882 | 0.126 |
| 1,000 | 4.798 | 4.866 | 0.068 |
| 5,000 | 4.835 | 4.856 | 0.021 |
| 20,000 | 4.847 | 4.848 | 0.001 |

The best of the sixty really scores 4.847. With 200 validation trips the typical winner claims to beat that
and is in fact worse than it. With 20,000 the problem has almost gone. Small
validation sets both flatter you and pick the wrong model.

Two defences follow. Keep an untouched test set, and use it once. And when data is too
scarce to spare a test set, use **nested cross-validation**: an inner loop tunes, an outer
loop scores the *whole tuning procedure* on folds the inner loop never saw. In scikit-learn
it is one search wrapped in another call:

```python
from scipy.stats import loguniform
from sklearn.datasets import load_diabetes
from sklearn.linear_model import Ridge
from sklearn.model_selection import KFold, RandomizedSearchCV, cross_val_score

X, y = load_diabetes(return_X_y=True)      # 442 rows: small enough to need this
inner = KFold(5, shuffle=True, random_state=0)
outer = KFold(5, shuffle=True, random_state=1)
search = RandomizedSearchCV(Ridge(), {"alpha": loguniform(1e-4, 1e2)},
                            n_iter=20, cv=inner, random_state=0,
                            scoring="neg_mean_absolute_error")
nested = -cross_val_score(search, X, y, cv=outer,
                          scoring="neg_mean_absolute_error")
```

The plain search reports 44.3 as its best inner score, and the nested estimate is 44.5: with one
hyperparameter there is little room to fool yourself. I repeated it with a decision tree, three
hyperparameters and 100 trials. The search claimed 48.2, and nested cross-validation said 50.5.
(Part of any such gap is that the outer folds train on a fifth fewer rows.) Nested cross-validation does not hand you a model. It tells you what to expect from
the procedure; you then run the search once on all the training data to get the model.

## A search space that makes sense

The space matters more than the search method. If the good region is outside it, no
algorithm will find it. If it is a thousand times too wide, most trials are wasted.

**Use a log scale for anything that multiplies.** Going from a learning rate of 0.01 to 0.02 changes a
model about as much as going from 0.1 to 0.2. Draw uniformly between 0.001 and 1 and 90% of
your trials land above 0.1. Draw uniformly in the logarithm and each factor of ten gets a third.
Learning rates, penalties, `C`, `gamma`, leaf counts and minimum leaf sizes go on a log scale.
Fractions such as column sampling or dropout stay linear.

**Start with the few that matter.** Four to six is plenty. Fix the rest at their
defaults and say so.

**Respect the couplings.** Halving the learning rate needs roughly twice the trees, so
tune the two together or fix the rate and let early stopping count the trees. In LightGBM
`num_leaves` and `max_depth` limit the same thing; tuning both is one knob wearing two hats.

**Look at where the winner sits.** A best value pressed against the edge of its range
means the range was wrong. Widen and rerun.

These are starting ranges I'd use on tabular data, to adjust once you see the first twenty trials:

| Model | Tune first, over this range; then |
|---|---|
| Ridge, lasso | penalty `alpha`: 1e-4 to 1e3, log<br>*Then:* elastic net `l1_ratio` 0 to 1 |
| Logistic regression | `C` (inverse penalty): 1e-4 to 1e2, log<br>*Then:* penalty type, class weight |
| SVM, RBF kernel | `C`: 1e-2 to 1e3, log<br>`gamma`: 1e-4 to 10, log<br>tuned together<br>*Then:* kernel; scale the inputs first |
| k-nearest neighbours | `n_neighbors`: 3 to 200, log<br>*Then:* distance weights, metric |
| Random forest | `max_features`: 0.2 to 1.0<br>`min_samples_leaf`: 1 to 100, log<br>*Then:* trees: as many as you can afford, no need to tune |
| XGBoost | `learning_rate`: 0.01 to 0.3, log<br>`max_depth`: 3 to 10<br>`min_child_weight`: 1 to 100, log<br>*Then:* `subsample`, `colsample_bytree` 0.5 to 1; `reg_lambda` 1e-3 to 10, log |
| LightGBM | `learning_rate`: 0.01 to 0.3, log<br>`num_leaves`: 15 to 255, log<br>`min_child_samples`: 5 to 200, log<br>*Then:* column and row sampling, `reg_lambda` |
| CatBoost | `learning_rate`: 0.01 to 0.3, log<br>`depth`: 4 to 10<br>*Then:* `l2_leaf_reg` 1 to 10, log |
| Neural net | learning rate: 1e-5 to 1e-1, log<br>*Then:* weight decay (log), width, depth, dropout 0 to 0.5, batch size |
| k-means, mixtures | number of groups: 2 to what people can act on<br>*Then:* see the unsupervised note below |
| HDBSCAN | `min_cluster_size`: the smallest useful group, up to 10 times that<br>*Then:* `min_samples` |

"Log" means draw on a log scale.

For what the boosting knobs do inside the algorithm, I wrote out
[one XGBoost round in matrices]({{ '/blog/2026/12/17/xgboost-in-matrix-notation/' | relative_url }}).

## How each method spends its budget

Every method answers two questions differently: *which configuration next*, and *how much
training does it deserve*.

Not all of them were run for this post. I ran grid search, random search, successive halving, TPE (in
Hyperopt and in Optuna), the median stopping rule and a two-objective search, and their numbers are
below. Quasi-random sequences, Hyperband, ASHA, BOHB, the Gaussian-process and SMAC surrogates, CMA-ES and
population-based training are described from their papers and docs. I haven't run those here.

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds09-budget.html %}</div>
  <figcaption>Above: 24 trials as a grid and at random, seen by the one setting that matters. Below: the successive-halving run from this post, 27 configurations sharing 896 trees. The hill and the points are an example; the halving counts are real.</figcaption>
</figure>

### By hand

Change one thing, look, change another. I'd do ten minutes of it to set the ranges. It isn't
reproducible and it misses interactions, so don't choose the final values this way.

### Grid search

List a few values per hyperparameter and try every combination. Simple, repeatable,
easy to run in parallel. The cost multiplies: five hyperparameters with five values each is
$$5^5 = 3{,}125$$ trials. Use it for one or two hyperparameters.

### Random search

Draw each trial at random from the ranges. It sounds worse than a grid and is usually
better, because in most problems only a few hyperparameters matter and you don't know which
([Bergstra and Bengio, 2012](https://jmlr.org/papers/v13/bergstra12a.html)). A 6 × 4 grid
tests six values of the important one, four times each. Twenty-four random trials test
twenty-four values of it.

There is a handy guarantee too. The chance that $$n$$ independent draws all miss the best 5% of the space
is $$0.95^n$$. At $$n = 60$$ that is 4.6%, whatever the number of dimensions. It is the best 5%
*of the space you drew*, though, which is little comfort if the space is bad.

**Quasi-random** sequences (Sobol, Halton) spread the points more evenly than chance and are
a free improvement when all trials run at once.

### Successive halving, Hyperband and ASHA

These save money on the second question. Give every configuration a small budget (a few
trees, a few epochs, a slice of the rows), throw away the worst, give the survivors more.
**Successive halving** keeps the best $$1/\eta$$ each round and multiplies the budget by
$$\eta$$; three is the usual choice. In the run drawn above, 27 configurations got 11 trees each,
the best 9 were grown on to 33, the best 3 to 100 and one to 300. Survivors carry on from the trees
they already have, so the bill is 896 trees instead of the 8,100 that 27 full runs would cost.

The weak point is a slow starter. A low learning rate looks terrible at 11 trees and may be
best at 1,000. **Hyperband** hedges by running several brackets, from "many configurations,
tiny start" to "few configurations, full budget"
([Li et al., 2018](https://jmlr.org/papers/v18/16-558.html)). **ASHA**, asynchronous successive
halving, promotes a trial as soon as it is in the top share of those seen so far, so parallel
workers never sit waiting ([Li et al., 2018](https://arxiv.org/abs/1810.05934)). A simpler
cousin is the **median rule**: stop a trial that is behind the median of earlier trials at the
same step.

### Bayesian optimisation

Use the finished trials to choose the next one. A cheap model of "score given
hyperparameters", the **surrogate**, is fitted to the trials so far. An **acquisition
function** turns it into a choice, trading off places that look good against places nobody has
tried. A common one is expected improvement: how much better than the current best
$$y^{*}$$ do we expect configuration $$x$$ to be, for a score we minimise?

$$
\text{EI}(x) = \mathbb{E}\left[\max\left(y^{*} - y(x),\; 0\right)\right]
$$

The versions differ in the surrogate:

- **Gaussian process (GP).** A smooth model with an honest uncertainty at every point.
  Excellent for up to about twenty continuous hyperparameters and expensive trials. Its cost grows
  with the cube of the number of trials, and it is less natural with categories and conditions.
- **TPE, the tree-structured Parzen estimator.** Splits past trials into a good group and
  the rest, models the density of each, $$\ell(x)$$ and $$g(x)$$, and proposes points where
  $$\ell(x)/g(x)$$ is high: common among the good, rare among the bad. Handles mixed and
  conditional spaces. It is what Hyperopt and Optuna use by default
  ([Bergstra et al., 2011](https://papers.nips.cc/paper_files/paper/2011/hash/86e8f7ab32cfd12577bc2619bc635690-Abstract.html)).
- **SMAC.** Uses a random forest as the surrogate. Strong on spaces with many categories and
  conditions.

All of them begin with a batch of random trials, because there is nothing to learn from yet.
Remember that; it decides the result of the experiment below. They also lose some of their
advantage in parallel: 50 trials launched together are 50 trials that learned nothing from
each other. **BOHB** combines Hyperband's budgets with a TPE-style choice.

### Evolutionary methods, population-based training

**Evolutionary** search keeps a population of configurations, mutates and mixes the best,
and repeats. **CMA-ES** is the strong version for continuous spaces: it adapts the shape
of the cloud it samples from. Both want hundreds or thousands of cheap trials.

**Population-based training** (PBT) is for long neural-net runs. A group of models trains
at once; every so often the weak ones copy the weights of the strong and nudge their
hyperparameters ([Jaderberg et al., 2017](https://arxiv.org/abs/1711.09846)). The result is a *schedule*,
such as a learning rate that falls over time, so you can't quote it as one configuration.

### Two objectives at once

Sometimes the best score is not what you want most. You want a good score *and* a small, fast
model. **Multi-objective** search returns the **Pareto front**: the trials
that can't be improved on one objective without losing on the other. Somebody then picks a
point on it, which is a business decision. TPE has a multi-objective form, and **NSGA-II** is the
standard evolutionary method for the job.

I ran 40 Optuna trials (its TPE sampler) on the small version of the taxi problem described in the next section, with two objectives, error and the
size of the saved model. Thirteen landed on the front. Three points from it: 0.16 MB for an MAE of 5.02,
0.36 MB for 4.89, and 0.73 MB for 4.83. The last doubling in size buys three seconds a trip.

### AutoML

**AutoML** (automated machine learning) widens the search from the settings of one model to the choice
of model, and often the preprocessing and the ensemble too. You give it a table, a target and a time
limit. FLAML searches over model families and their settings inside the limit, starting with the cheap
ones. AutoGluon mostly skips the search: it trains a fixed list of strong models and stacks them.

I'd use one as a baseline to beat, or when a good tabular model is needed by this afternoon. It does not
replace the rest of this post. It will not notice leakage, pick your metric, or choose a split that
copies how the model is used, and a stack of twenty models is harder to ship and explain than one. I
haven't run either here.

### Which one when

{% include run-label.html run="part" text="grid, random, halving, TPE and a two-objective search; the rest is from papers and docs" %}

| Your situation | What I'd use |
|---|---|
| One or two hyperparameters | grid |
| Trials take seconds and run in parallel | random or quasi-random, 60 or more |
| 25 to several hundred trials, mixed space | TPE |
| Trials take hours, few continuous knobs | Gaussian process |
| Training is iterative (trees, epochs) | any of the above plus halving, Hyperband or ASHA |
| Thousands of cheap trials, continuous space | CMA-ES |
| Long neural-net runs, a cluster | ASHA first, PBT if schedules matter |
| Accuracy against size or speed | multi-objective TPE or NSGA-II |
| No time, or you want a bar to beat | AutoML with a time limit |
| One trial needs its own large machine | a cloud tuning service (table below) |
| Little data | few knobs, repeated cross-validation, and prefer the simpler of near-equals |

## Grid, random, Hyperopt and Optuna on the same budget

Now the same job for each. To afford repeats I shrank the problem: 15,000 training trips
instead of 300,000, at most 300 trees, 24 trials per search. That is why the errors in this section
sit near 4.8 minutes while the full model scores 3.90: less data, fewer trees, the same fourteen columns.
Compare the methods with each other here, and not with the first table. Trips from 1 to 15 April steer
the search; trips from 16 to 30 April are only read afterwards. Random search, Hyperopt and Optuna each ran
five times with different seeds, because one run of a random procedure tells you very little.

The part they share:

```python
import lightgbm as lgb
import numpy as np
from sklearn.metrics import mean_absolute_error

from taxi.data import SEED, TRAIN, VALID, load
from taxi.model import make_pipeline

train = load(TRAIN).sample(15_000, random_state=SEED)
april = load(VALID)
early = april[april["pickup_at"].dt.day <= 15]

prepare = make_pipeline()[:-1]        # every step but the model
X_train = prepare.fit_transform(train)
X_early = prepare.transform(early)

RANGES = {                            # low, high, log scale?
    "n_estimators": (50, 300, False),
    "learning_rate": (0.02, 0.3, True),
    "num_leaves": (7, 127, True),
    "min_child_samples": (5, 100, True),
    "colsample_bytree": (0.5, 1.0, False),
    "reg_lambda": (1e-3, 10, True),
}
WHOLE = {"n_estimators", "num_leaves", "min_child_samples"}

def build(params):
    params = {k: round(v) if k in WHOLE else v for k, v in params.items()}
    return lgb.LGBMRegressor(objective="l1", random_state=SEED,
                             n_jobs=2, verbose=-1, **params)

def score(params):
    model = build(params).fit(X_train, train["duration_min"])
    return mean_absolute_error(early["duration_min"], model.predict(X_early))
```

**Random search** needs only a sampler. With cross-validation instead of a holdout you'd
use `RandomizedSearchCV`, which does the loop for you.

```python
from scipy.stats import loguniform, uniform
from sklearn.model_selection import ParameterSampler

space = {k: loguniform(a, b) if log else uniform(a, b - a)
         for k, (a, b, log) in RANGES.items()}
trials = [(score(p), p)
          for p in ParameterSampler(space, n_iter=24, random_state=0)]
best_mae, best_params = min(trials, key=lambda t: t[0])
```

**Hyperopt** describes the space with `hp` objects and minimises a function with `fmin`.
Mind that `hp.loguniform` takes the *logarithms* of the limits.

```python
from hyperopt import Trials, fmin, hp, tpe

space = {k: hp.loguniform(k, np.log(a), np.log(b)) if log else hp.uniform(k, a, b)
         for k, (a, b, log) in RANGES.items()}
history = Trials()
best_params = fmin(score, space, algo=tpe.suggest, max_evals=24, trials=history,
                   rstate=np.random.default_rng(0))
```

A trap to know: with `hp.choice`, `fmin` returns the *position* of the chosen
option, not its value. Pass the result through `hyperopt.space_eval(space, best_params)` to
get the real one.

**Optuna** asks for values inside the objective, so the space is ordinary Python. An `if` in
the function gives you a conditional space, such as `gamma` only when the kernel is RBF.

```python
import optuna

def objective(trial):
    return score({k: trial.suggest_float(k, a, b, log=log)
                  for k, (a, b, log) in RANGES.items()})

study = optuna.create_study(direction="minimize",
                            sampler=optuna.samplers.TPESampler(seed=0))
study.optimize(objective, n_trials=24)
study.best_value, study.best_params
```

### What happened

{% include run-label.html run="yes" %}

| Search, 24 trials | Best MAE, 1–15 April (min) | Its range over five seeds | Winners on 16–30 April (min) |
|---|---|---|---|
| No tuning, defaults | 5.108 | one fit | 5.179 |
| Grid, 2 × 3 × 2 × 2 | 4.851 | one run | 4.918 |
| Random | 4.824 | 4.792 to 4.840 | 4.888 |
| Hyperopt TPE, defaults | 4.807 | 4.779 to 4.846 | 4.875 |
| Hyperopt TPE, 10 warm-up trials | 4.796 | 4.780 to 4.828 | 4.864 |
| Optuna TPE, defaults | 4.787 | 4.770 to 4.810 | 4.847 |

The second and last columns are averages over the five seeds; the grid and the defaults have no seed to vary.

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds09-race.html %}</div>
  <figcaption>Best validation error so far, averaged over five seeds (the grid has one run). The bars on the right run from the best seed to the worst. The axis covers less than half a minute, so the gaps look larger than they are.</figcaption>
</figure>

The averages fall in the textbook order, and they keep it on the second half of April. The sizes matter more.
Any search at all bought 0.26 to 0.32 minutes. Choosing the best method over the worst bought
another 0.06, or four seconds a trip. Seeds of the same method differ by up to 0.07, and the three
ranges overlap: the best random run (4.792) beat three of the five Hyperopt runs and one of the five
Optuna runs. One run each could easily have shown a different order.

So this experiment does not crown a winner among the three. The only gap that stands clear of the seed
noise is Optuna over random search, 0.037 on average, and five seeds is a thin base even for that.

The interesting part is *when* the guided searches start to work. Both open with random
trials: 20 by default in Hyperopt, 10 in Optuna. Average error of the trials they proposed:

{% include run-label.html run="yes" %}

| Search | Trials 1–10 | 11–20 | 21–24 |
|---|---|---|---|
| Random | 5.10 | 5.11 | 5.13 |
| Hyperopt, defaults | 5.07 | 5.05 | 4.86 |
| Hyperopt, 10 warm-up | 5.07 | 4.94 | 4.86 |
| Optuna | 5.11 | 4.86 | 4.82 |

With 24 trials, default Hyperopt was a random search for the first 20. Give it the same
warm-up as Optuna (`functools.partial(tpe.suggest, n_startup_jobs=10)`) and half the gap goes. What
remains is within the noise of five seeds. So I wouldn't choose between them on accuracy. I prefer
Optuna because conditional spaces, pruning, resumable studies and plots come built in.

The grid has a different problem. Its best point used the largest learning rate and the most trees it
was offered, which says the ranges should move, and it never touched two of the six settings.

### Stopping trials early

Optuna can also cut a trial short. The model reports its score as it trains, and a **pruner**
decides whether to go on. This is the median rule on 60 trials, each growing up to 300 trees:

```python
def reporter(trial):
    def callback(env):                # LightGBM calls this after every tree
        trees = env.iteration + 1
        if trees % 25 == 0:
            trial.report(env.evaluation_result_list[0][2], step=trees)
            if trial.should_prune():
                raise optuna.TrialPruned
    return callback

def pruned_objective(trial):
    p = {k: trial.suggest_float(k, a, b, log=log)
         for k, (a, b, log) in RANGES.items() if k != "n_estimators"}
    model = build(p | {"n_estimators": 300})
    model.fit(X_train, train["duration_min"],
              eval_X=X_early, eval_y=early["duration_min"],
              eval_metric="l1", callbacks=[reporter(trial)])
    return mean_absolute_error(early["duration_min"], model.predict(X_early))

study = optuna.create_study(
    direction="minimize", sampler=optuna.samplers.TPESampler(seed=SEED),
    pruner=optuna.pruners.MedianPruner(n_startup_trials=5, n_warmup_steps=50))
study.optimize(pruned_objective, n_trials=60)
```

It stopped 15 of the 60 trials, grew 14,975 trees instead of 18,000, and reached 4.755. A
saving of 17% is modest. Once TPE has found the good region most new trials are
decent, and a median rule has little to cut.

The hand-made successive halving in the sketch was the bargain: 27 random configurations, 896 trees,
4.797 in about seven seconds. The average random search reached 4.824 and took nearly a
minute on the same busy laptop. The halving figure is a single run with one seed, against five for
the others, and it sits inside their ranges. Read it as promising, not proven. When training is
iterative, how you spend each trial can matter as much as how you pick it.

### Which setting mattered

Optuna can estimate how much each hyperparameter explains of the variation in score
(`optuna.importance.get_param_importances`). On my 120 random trials, the fANOVA method gave
learning rate 45%, number of leaves 43%, trees 11%, and the other three under 1% each. Optuna's
default method, PED-ANOVA, looks at what separates the best trials and gave leaves 51%, learning
rate 23%, trees 15%, column sampling 8%. Either way two or three knobs do nearly all the work.

### The search that chose the final model

The real study is `python -m taxi.model tune` in the companion project: Optuna's TPE, 25
trials, all 300,000 training trips, scored on the whole of April. Every later part uses what it chose:

| Setting | Chosen | Range searched |
|---|---|---|
| `n_estimators` | 500 | 200 to 800 |
| `learning_rate` | 0.1022 | 0.02 to 0.2, log |
| `num_leaves` | 182 | 15 to 255, log |
| `min_child_samples` | 21 | 10 to 200, log |
| `colsample_bytree` | 0.6416 | 0.5 to 1 |
| `reg_lambda` | 0.0018 | 0.001 to 10, log |

Only `reg_lambda` sits near an edge. The search wanted almost none of that penalty, and it hardly
mattered in the small runs either, so I leave the range alone.

## Early stopping and the number of trees

Boosting adds trees one at a time, so one training run shows you the validation error at
every tree count. **Early stopping** uses that: stop when the score hasn't improved for a
number of rounds (the patience), and keep the best count. The same idea sets the number of epochs for a neural net.

```python
from taxi.model import FINAL_PARAMS

jan_feb = load(TRAIN[:2]).sample(60_000, random_state=SEED)
march = load(TRAIN[2:]).sample(30_000, random_state=SEED)
prep = make_pipeline()[:-1]
X_fit, X_stop = prep.fit_transform(jan_feb), prep.transform(march)

model = build(FINAL_PARAMS
              | {"n_estimators": 3000, "learning_rate": 0.1, "num_leaves": 63})
model.fit(X_fit, jan_feb["duration_min"],
          eval_X=X_stop, eval_y=march["duration_min"],
          callbacks=[lgb.early_stopping(50)])
model.best_iteration_
```

`eval_X` and `eval_y` are the current names; the older `eval_set` still works in LightGBM 4.7
with a deprecation warning. Three learning rates, everything else the same:

| Learning rate | Trees kept | MAE on March, used to stop (min) | MAE on April (min) |
|---|---|---|---|
| 0.2 | 764 | 4.158 | 4.305 |
| 0.1 | 1,251 | 4.147 | 4.299 |
| 0.05 | 2,787 | 4.133 | 4.278 |

Halve the rate and you need roughly twice the trees, for a small gain and a longer fit. A workable
routine is to tune at a rate around 0.1, then lower it at the end if training time allows.

The stopping data has been used to make a choice, so its score is flattered like any other
validation score. That is why I stop on March and read April. Inside cross-validation, stop on a
slice of the training folds, or average the best counts across folds.

## Which library

{% include run-label.html run="part" text="scikit-learn, Hyperopt and Optuna; the other rows are from the docs, December 2026" %}

| Library | What it gives you | Reach for it when |
|---|---|---|
| [scikit-learn](https://scikit-learn.org/stable/modules/grid_search.html) | grid, random and successive halving, with cross-validation built in | quick trials on a `Pipeline`; halving is still marked experimental |
| [Hyperopt](https://github.com/hyperopt/hyperopt) | random, TPE, adaptive TPE; parallel runs on Spark or MongoDB | you have Hyperopt code or Spark already |
| [Optuna](https://optuna.readthedocs.io/en/stable/) | TPE, GP, CMA-ES, NSGA-II, grid, quasi-random; pruning; several objectives; resumable studies | my default for a new project |
| [Ray Tune](https://docs.ray.io/en/latest/tune/api/schedulers.html) | trials across a cluster; ASHA, PBT, BOHB | many machines or GPUs |
| [KerasTuner](https://keras.io/keras_tuner/) | random, Bayesian, Hyperband for Keras models | the model is Keras |
| [SMAC3](https://automl.github.io/SMAC3/latest/) | Bayesian search with a random-forest surrogate | many categorical or conditional settings |
| [FLAML](https://microsoft.github.io/FLAML/docs/Use-Cases/Task-Oriented-AutoML/) | picks model and settings inside a time budget | a strong tabular baseline in minutes |
| [AutoGluon](https://auto.gluon.ai/stable/tutorials/tabular/tabular-essentials.html) | trains many models and stacks them | accuracy matters more than a simple model |

Hyperopt went from 2021 to July 2026 without a release; version 0.3.0 ended that gap. In Optuna, the
GP sampler needs PyTorch and the CMA-ES one needs the `cmaes` package. I haven't run those two samplers,
Ray Tune, KerasTuner, SMAC3, FLAML or AutoGluon here; those rows follow their docs.

The clouds run the same kinds of search as a managed service. You hand over a training script or
container that reports a metric, and they start and stop the machines.

{% include run-label.html run="no" %}

| Service | Search methods in its docs |
|---|---|
| [Amazon SageMaker AI automatic model tuning](https://docs.aws.amazon.com/sagemaker/latest/dg/automatic-model-tuning-how-it-works.html) | grid, random, Bayesian, Hyperband |
| Gemini Enterprise Agent Platform (formerly Vertex AI), through [Vizier](https://docs.cloud.google.com/gemini-enterprise-agent-platform/machine-learning/vizier/overview) | grid, random, Bayesian by default |
| [Azure Machine Learning sweep jobs](https://learn.microsoft.com/en-us/azure/machine-learning/how-to-tune-hyperparameters) | grid, random (with Sobol), Bayesian; bandit, median and truncation stopping |

I haven't run these either. They earn their place when one trial needs its own large machine.

<div class="old-anchor" id="if-you-came-from-another-track"></div>

## If you came from the classification or unsupervised track

**Classification.** Tune on a score that uses the probabilities: log loss, or average
precision when positives are rare. Accuracy and F1 at a fixed 0.5 cut-off are jumpy and mix
up two decisions. Stratify the folds. Choose the threshold after the search, on
validation predictions, and calibrate if you need real probabilities. Leave class weights such as
`scale_pos_weight` out of the space when the probabilities matter, because they distort them.
[Part 7]({{ '/blog/2026/12/28/ds-pipeline-07-classification/' | relative_url }}) has the details.

**Unsupervised.** There is no error to minimise, and maximising an internal score such as
the silhouette (how much closer each point is to its own group than to the next) rewards tidy
shapes, not useful groups. Try a short list, keep the settings whose groups are *stable* when you
resample the data, and let the people who'll use the groups choose among those. If the groups feed a
supervised model, tune on that model's validation score. Tracking, segment checks and the model
card below all still apply to you.

## Tracking the runs

An **experiment tracker** stores,
for each run, the settings, the metrics, the code version, the data used and the files
produced. [MLflow](https://mlflow.org/docs/latest/ml/tracking/) is a widely used open-source one. It
runs on your laptop with a SQLite file as its store, the default in current
versions (the older plain-folder store is
[in maintenance mode](https://mlflow.org/docs/latest/self-hosting/architecture/backend-store/)).

This ran for real: one parent run, eight child runs, and the best model saved.

```python
from pathlib import Path

import mlflow
from mlflow.models import infer_signature

from taxi.data import AT_PICKUP

store = Path("artifacts/part09").resolve()
store.mkdir(parents=True, exist_ok=True)
mlflow.set_tracking_uri(f"sqlite:///{store}/mlflow.db")
if mlflow.get_experiment_by_name("taxi-duration") is None:
    mlflow.create_experiment("taxi-duration",
                             artifact_location=(store / "mlartifacts").as_uri())
mlflow.set_experiment("taxi-duration")

trips = load(TRAIN).sample(20_000, random_state=SEED)

def tracked_objective(trial):
    params = {
        "n_estimators": trial.suggest_int("n_estimators", 50, 300),
        "learning_rate": trial.suggest_float(
            "learning_rate", 0.02, 0.3, log=True),
        "num_leaves": trial.suggest_int("num_leaves", 7, 127, log=True),
    }
    with mlflow.start_run(nested=True, run_name=f"trial-{trial.number}"):
        pipe = make_pipeline(**params).fit(trips, trips["duration_min"])
        mae = mean_absolute_error(april["duration_min"], pipe.predict(april))
        mlflow.log_params(params)
        mlflow.log_metric("valid_mae", mae)
    return mae

with mlflow.start_run(run_name="optuna-tpe") as parent:
    mlflow.set_tags({"train_months": "2024-01..03", "valid_month": "2024-04"})
    study = optuna.create_study(direction="minimize",
                                sampler=optuna.samplers.TPESampler(seed=SEED))
    study.optimize(tracked_objective, n_trials=8)
    mlflow.log_dict(study.best_params, "best_params.json")

    best = make_pipeline(**study.best_params).fit(trips, trips["duration_min"])
    example = april[AT_PICKUP].head(3)
    info = mlflow.sklearn.log_model(
        best, name="model", input_example=example,
        signature=infer_signature(example, best.predict(example)),
        serialization_format="cloudpickle")
```

**Parameters** are what you set, **metrics** are what you measured, and **artefacts** are files: plots,
tables, the model. The **signature** is the model's contract: column names, types and output shape. This one
lists the eleven pickup-time columns I passed in (the pipeline ignores one, the month), and says that
`passenger_count` may be missing and that the model returns one number per row. MLflow checks inputs against it at prediction time. It also warned me that
the integer columns cannot hold a missing value; if yours can go missing in production, declare them as floats.

Always reload what you saved and compare. Here the reloaded model gave the same predictions on 1,000
April trips, to the last digit:

```python
again = mlflow.pyfunc.load_model(info.model_uri)
thousand = april[AT_PICKUP].head(1000)
np.abs(again.predict(thousand) - best.predict(thousand)).max()   # 0.0

mlflow.search_runs(
    filter_string=f"tags.mlflow.parentRunId = '{parent.info.run_id}'",
    order_by=["metrics.valid_mae ASC"])
```

`mlflow ui --backend-store-uri sqlite:///artifacts/part09/mlflow.db` opens the browser view, where you
can sort and plot runs. MLflow warns that cloudpickle files can run code when loaded; what to do
about that, and the model registry, are in
[Part 10]({{ '/blog/2026/12/28/ds-pipeline-10-packaging/' | relative_url }}).

The alternatives do the same job with a different host. [Weights & Biases](https://docs.wandb.ai/) and
[Comet](https://www.comet.com/docs/v2/) are hosted. SageMaker AI
offers [managed MLflow](https://docs.aws.amazon.com/sagemaker/latest/dg/mlflow.html), Azure Machine Learning
[works with MLflow tracking](https://learn.microsoft.com/en-us/azure/machine-learning/concept-mlflow),
and Agent Platform has
[its own experiments service](https://docs.cloud.google.com/gemini-enterprise-agent-platform/machine-learning/experiments/intro-vertex-ai-experiments).
Older tutorials recommend Neptune; its hosted service
[shut down in March 2026](https://docs.neptune.ai/transition_hub).

MLflow is the only tracker I ran for this post; the others are named from their docs.

Whatever you use, log the four things people forget: the Git commit, which rows were used, the seed, and
the failures.

## Choosing between finalists

A search ends with a handful of near-equal candidates.

**Pair the errors.** Score both models on the same rows and look at the difference per row.
Rows that are hard for everyone cancel out.

**Resample the right unit.** Trips on the same day share weather and traffic, so 100,000 trips
are not 100,000 independent facts. A **bootstrap** (redraw the data with replacement many
times and watch how the answer moves) should redraw whole days here.

```python
import pandas as pd

def day_bootstrap(diff, day, n=2000):
    g = pd.DataFrame({"d": diff, "day": day}).groupby("day")["d"]
    g = g.agg(["sum", "size"]).to_numpy()
    i = np.random.default_rng(SEED).integers(0, len(g), (n, len(g)))
    means = g[i, 0].sum(1) / g[i, 1].sum(1)
    return diff.mean(), np.quantile(means, [0.025, 0.975])

full = load(TRAIN)
error = {}
for name, params in (("default", {}), ("tuned", FINAL_PARAMS)):
    fitted = make_pipeline(**params).fit(full, full["duration_min"])
    error[name] = (april["duration_min"] - fitted.predict(april)).abs()
day_bootstrap(error["tuned"] - error["default"], april["pickup_at"].dt.date)
```

I compared four finalists on April, all trained on January to March: LightGBM with default
settings, the tuned LightGBM, a CatBoost model with hand-set values (600 trees, depth 8, learning
rate 0.15), and a **blend**, the plain average of the last two.

| Comparison, April MAE (min) | Difference (min) | 95% interval, by day |
|---|---|---|
| tuned (3.895) − default (4.098) | −0.203 | −0.220 to −0.184 |
| tuned (3.895) − CatBoost (3.953) | −0.057 | −0.066 to −0.049 |
| blend (3.906) − tuned (3.895) | +0.011 | +0.006 to +0.015 |

Each interval comes from the function above: redraw the 30 April days with replacement 2,000 times,
recompute the mean difference each time, and take the 2.5th and 97.5th percentiles. Thirty days is a small
number of units to resample, so treat the ends as approximate. Treating trips as independent would have made the first interval over a third narrower. April also
chose the tuned settings, so that model's lead is slightly flattered, though with 25 trials and 100,000
rows the winner's curse table suggests the flattery is tiny. CatBoost had no search at all, so this
is not a verdict on the two libraries.

**Statistically different is not the same as worth it.** The gap to CatBoost is about three seconds
a trip: real here, and nobody would notice. Write down the smallest gain you'd act on before you look.
When candidates are within it, take the simpler, faster or better understood one. A
well-known version is the **one-standard-error rule**: the simplest model within one
standard error of the best.

The loss function is a plain tie. [Part 6]({{ '/blog/2026/12/28/ds-pipeline-06-regression/' | relative_url }})
trained these same settings on squared error and got 3.88 on April against 3.90 for absolute error, with a by-day interval on the
gap from −0.02 to 0.05. The settings had been tuned for absolute error, too. The series keeps absolute error for
consistency; it did not win.

### Would an ensemble do better?

An **ensemble** combines models. **Averaging** takes the mean of their predictions. **Stacking**
trains a small model on their out-of-fold predictions, to learn how much to trust each. Both work best
when the members make *different* mistakes. Mine are two boosted-tree models on the same
fourteen columns, and the plain average came out slightly worse than the better one alone. A neural
net or nearest-neighbour model beside the trees would have more to add.

The price is two models to train, ship, explain and monitor. I'd pay it only when a 1% gain is worth real money.

## The test set, once, and the refit

Every choice is now fixed: features, loss, settings. Only now is May 2024 scored. You may have met
May already, because a series is not read in the order it was built:
[Part 1]({{ '/blog/2026/12/28/ds-pipeline-01-the-map/' | relative_url }}) previews this very table,
[Part 4]({{ '/blog/2026/12/28/ds-pipeline-04-eda-preprocessing/' | relative_url }}) prints one May error to show a
model ageing, and [Part 7]({{ '/blog/2026/12/28/ds-pipeline-07-classification/' | relative_url }}) checks its
finished classifier there. Each of those says it is a look that chose nothing, and that is the rule that counts:
no feature, loss, setting or model in the series was picked on May. MAE in minutes:

| MAE (min) | April (validation) | May (test) |
|---|---|---|
| Overall median | 8.68 | 9.41 |
| Route median | 4.97 | 5.59 |
| LightGBM, default settings | 4.10 | 4.63 |
| LightGBM, tuned | 3.90 | 4.40 |
| Tuned, refitted on January to April | | **4.30** |

The tuned model is half a minute worse on May. Is that overfitting to April? Look at the route median,
which had no tuning at all: it got worse by the same proportion. The model's error is 78% of that
baseline's in April and 79% in May. May is a harder month, and the model kept its edge. Without a
baseline beside the score you couldn't tell those two stories apart.

Then you stop. If May disappoints and you go back to tune some more, May has become a second
validation set and you need new data for an honest number. In your own project, score
only the final choice and the baseline.

### Refit on everything

The last row is the same recipe trained again with April added. The data is larger and
fresher, and 4.40 became 4.30. That refitted model is the one that ships, saved as
`artifacts/duration_model.joblib`, and the rest of the series uses it.

**Which score do I report?** The refit still leaves May unseen, so 4.30 is an honest test score. Many
teams refit once more with the test month included before release. That is sensible when the world
moves, but the resulting model has no holdout score. Its first honest one comes from live data.

**How many trees?** With early stopping, a refit has nothing left to stop on. Reuse the count
you found, or scale it with the rows. Continuing the earlier example (stop on March, judge on April), I
added the March trips back, which made the training set 1.5 times larger:

| Trained on | Trees | April MAE (min) |
|---|---|---|
| January and February | 1,251 | 4.299 |
| January to March | 1,251 | 4.122 |
| January to March | 1,876 | 4.115 |

The refit was worth 0.18 minutes. The tree count barely mattered. I'd keep the count when in doubt.

## Explaining the model

Three different questions get called explainability:

- **Which inputs does the model rely on overall?** Permutation importance, or average SHAP size.
- **How does the prediction move as one input changes?** Partial dependence.
- **Why did this one trip get this prediction?** SHAP values.

**Permutation importance** shuffles one column in held-out data and measures how much the score drops.
**SHAP** (Shapley additive explanations) shares out one prediction among the inputs. The idea comes
from game theory: average each feature's effect over all the orders in which features could be
revealed. The shares add up exactly:

$$
\hat{y}(x) = \phi_0 + \sum_{j=1}^{m} \phi_j(x)
$$

where $$\phi_0$$ is the model's average prediction over the trips it was trained on (15.0 minutes here) and
$$\phi_j$$ is feature $$j$$'s share, in minutes. A share of +6.7 says: for this trip, knowing this
feature's value moved the prediction 6.7 minutes above what the model would say without it. It is a statement
about the model's arithmetic. It does not say the trip would be 6.7 minutes shorter if the feature changed.
Tree models have a fast exact algorithm for it, and I checked the sum: over 1,000 trips the two sides
agree to twelve decimal places.

```python
import joblib
import shap

from taxi.data import TEST
from taxi.features import CAT, NUM

final = joblib.load("artifacts/duration_model.joblib")
sample = load(TEST).sample(1000, random_state=SEED)
X = pd.DataFrame(final[:-1].transform(sample), columns=NUM + CAT)

explainer = shap.TreeExplainer(final[-1])
values = explainer.shap_values(X)     # 1,000 trips x 14 features, in minutes
pd.Series(np.abs(values).mean(0), X.columns).sort_values(ascending=False)
```

The six largest, on 1,000 May trips:

| Feature | Average SHAP size (min) | MAE increase when shuffled (min) |
|---|---|---|
| `pair_median_min`, the route's usual minutes | 5.55 | 5.21 |
| `hour` | 1.52 | 1.05 |
| `pair_median_miles`, the route's usual miles | 1.43 | 0.70 |
| `dow`, day of the week | 0.74 | 0.25 |
| `do_median_min`, usual minutes to this drop-off zone | 0.47 | 0.60 |
| `do_borough` | 0.41 | 0.52 |

The model is mostly "how long does this route usually take", adjusted for the clock.
A driver would do it the same way.

And one trip: a Monday between 6 and 7 pm, from JFK Airport to the Lower East Side.

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds09-onetrip.html %}</div>
  <figcaption>How the final model gets from its average prediction to 45.9 minutes for one real trip in May. The trip took 47.5. Each step is rounded to one decimal; unrounded they sum to 45.93.</figcaption>
</figure>

**Partial dependence** sets one feature to the same value in every row, averages the predictions, and
repeats along a range. For the hour, the average runs from 10.4 minutes at 4 am to
17.7 at 3 pm. The average hides differences, so look at the individual lines too
(**ICE**, individual conditional expectation): across the day, the middle trip's prediction moves by
6.5 minutes, and one trip in ten moves by 16 minutes or more.

There is a trap in drawing that curve. The data also has `is_night`, so if you change `hour` alone, some
rows say "3 am, not night": trips that cannot exist. Moving the two together changes the 3 am average
from 11.5 to 10.6 minutes.

That is the general limit of these tools:

- **Correlated features share or steal credit.** Usual minutes and usual miles carry much of the
  same information. Shuffle one and the other covers for it, so permutation understates both. SHAP
  splits the credit between them in a way that depends on which one the trees happened to split on, so
  neither share is "the effect of distance". Read correlated features as a group.
- **They describe the model, not the city.** A big share for `hour` doesn't prove the hour causes delay.
- **They can explain a bad model beautifully.** A feature that is far too important is a reason to go
  and check it for leakage.
- **Built-in "gain" importance** in tree libraries is measured on training data and favours columns with
  many values. Don't use it on its own.

For models other than trees, SHAP has slower approximations, and neural nets have gradient methods such as
integrated gradients. [ML Atlas: Explainability](https://yaksh-patel.github.io/ml-guide/#explain) goes further.
Be careful with older cloud tutorials: [SageMaker Clarify](https://docs.aws.amazon.com/sagemaker/latest/dg/clarify-model-explainability.html)
is closed to new customers, and Google switches off
[Vertex Explainable AI](https://docs.cloud.google.com/vertex-ai/docs/explainable-ai/overview) on 16 March 2027.
For new work I'd run the `shap` library myself.

## Segments, the model card and sign-off

One average hides who gets the bad predictions. Cut the test month into groups that mean something to
the people using the model:

| May test segment | Trips | Route median MAE (min) | Model MAE (min) |
|---|---|---|---|
| All | 100,000 | 5.50 | 4.30 |
| Pickup in Manhattan | 88,963 | 4.64 | 3.73 |
| Pickup in Queens | 8,907 | 11.92 | 8.71 |
| Pickup in Brooklyn | 1,492 | 14.10 | 9.60 |
| Pickup in the Bronx | 303 | 20.62 | 12.72 |
| To or from an airport | 10,077 | 11.95 | 8.55 |
| Weekday, 3 pm to 7 pm | 20,045 | 7.01 | 5.25 |
| Night, 10 pm to 6 am | 17,275 | 4.33 | 3.08 |
| Rare or unseen route | 4,250 | 18.89 | 10.41 |

The model is the refit, and the route medians beside it come from the same four months, January to April.
That is why the first row reads 5.50 and not the 5.59 of the table above, which used medians from January to March.

The same segments again, for the direction of the miss. The **average error** is actual minus predicted, the
same way round as in Parts 6 and 13: a plus means trips took longer than the model said.

| May test segment | Median trip (min) | Average error (min) | Within 5 min |
|---|---|---|---|
| All | 13.5 | +2.1 | 74% |
| Pickup in Manhattan | 12.4 | +1.7 | 78% |
| Pickup in Queens | 36.9 | +6.2 | 48% |
| Pickup in Brooklyn | 24.9 | +3.2 | 43% |
| Pickup in the Bronx | 31.3 | +5.1 | 31% |
| To or from an airport | 38.6 | +6.3 | 48% |
| Weekday, 3 pm to 7 pm | 14.9 | +3.2 | 67% |
| Night, 10 pm to 6 am | 12.2 | +1.0 | 84% |
| Rare or unseen route | 28.1 | +4.7 | 39% |

**It beats the baseline in every segment, and it is not equally good in all of them.** A passenger in the
Bronx gets a far worse estimate than one in Manhattan. Longer trips explain part of that, and thin data
another part. The Bronx figure rests on 303 trips out of 100,000, so it is itself rough: a few very long
trips could move it by a minute or more. Report the count beside any segment score.

**It predicts too low on average, in every segment.** The model minimises absolute error, so it aims at the *median* trip.
Durations have a long right tail, the median sits below the mean, and so an average error above zero is
expected. The size is worth watching: the version trained to March averaged +1.5 minutes on April, and the
refit averages +2.1 on May. [Part 13]({{ '/blog/2026/12/28/ds-pipeline-13-monitoring/' | relative_url }}) follows
that number month by month and finds it had been climbing since January. If arriving late hurts your users more than arriving early, predict a higher
quantile, as [Part 6]({{ '/blog/2026/12/28/ds-pipeline-06-regression/' | relative_url }}) shows.

**This is also where a fairness check starts.** The data holds nothing personal, but a pickup zone stands in
for neighbourhood, and neighbourhood for income and ethnicity. For decisions about people, compare error
rates across protected groups, decide which gap is acceptable *before* you see it, and take legal advice
where the law applies. Removing the sensitive column is not enough when others stand in for it.
[ML Atlas: Responsible AI](https://yaksh-patel.github.io/ml-guide/#responsibleai) covers the definitions.

### The model card

A **model card** is a page that travels with the model and says what it is for, how it was
tested and where it fails ([Mitchell et al., 2018](https://arxiv.org/abs/1810.03993)). This is the one for
the taxi model; copy the left column for yours.

| Field | Taxi duration model |
|---|---|
| Name, version | `duration_model`, first version, December 2026 |
| Owner | Yaksh Patel |
| What it does | Predicts trip length in minutes for a New York yellow taxi, at pickup |
| Intended use | Teaching example, shaped like an arrival-time estimate |
| Not for | Pricing, judging drivers, other cities, other vehicle types |
| Inputs | Ten columns known at pickup: zones, boroughs, vendor, passenger count, hour, weekday, weekend and night flags |
| Output | One number, in minutes: an estimate of the median, not a promise |
| Training data | NYC TLC yellow taxi records, January to April 2024, 100,000 cleaned trips sampled per month |
| Removed rows | Under 1 or over 180 minutes; distance zero or 100 miles and over; fare or total not above zero; dates outside the month |
| Method | Route history features, then LightGBM on absolute error, 500 trees of up to 182 leaves |
| How chosen | Optuna TPE, 25 trials, validated on April 2024 |
| Test result | MAE 4.30 minutes on May 2024, against 5.50 for the route median from the same four months; 74% within 5 minutes, 90% within 9.6 |
| Weak spots | MAE 12.7 on Bronx pickups (303 test trips), 10.4 on rare routes, 8.6 on airport trips; predicts 2.1 minutes too low on average (actual minus predicted, +2.1) |
| Assumes | Traffic like early 2024; knows nothing of weather, events or road closures |
| Sensitive data | No personal fields; zones can stand in for neighbourhood income |
| Known risk | Congestion pricing began on 5 January 2025, after the training data |
| Next improvement | Zone geometry, then last-hour pace once a live feed exists |
| Reproduce | `python -m taxi.model`, seed 42 |

[Part 13]({{ '/blog/2026/12/28/ds-pipeline-13-monitoring/' | relative_url }}) looks at how it did in January 2025.

### Sign-off

Before the model leaves your hands, somebody other than you should be able to answer yes to all of these:

- Does it beat the agreed baseline by the agreed amount, on a test set used once?
- Are the weakest segments written down, and accepted by the person who owns the decision?
- Do the most important features make sense to someone who knows the business?
- Can a second person rebuild it from the commit and the data reference?
- Is there a fallback when it fails? For this one, the route median.
- Does it have a named owner?

What goes to [Part 10]({{ '/blog/2026/12/28/ds-pipeline-10-packaging/' | relative_url }}): the fitted
pipeline, its settings, its signature, its scores and this card.

## Mistakes I'd watch for

1. **Reaching for a search when a feature is missing.** Default settings with route features beat the tuned settings without them.
2. **Preparing the data once on all rows, then cross-validating.** The scaler and the target encoder have already seen the validation fold.
3. **Quoting the best trial's score as the result.** It is the luckiest number in the study.
4. **Peeking at the test set between searches.** Each peek turns it a little more into validation data.
5. **A linear scale for a learning rate**, which spends nine tenths of the trials in the top factor of ten.
6. **Comparing two search methods on one seed.** My five Hyperopt runs differed from each other by more than the average gap between random search and Optuna.
7. **Judging a guided search before its warm-up ends.** For its first 20 trials, default Hyperopt is a random search.
8. **Reading importance as cause.** It says what the model used.

## Checklist

- The baseline and the default model are scored first, so you know what there is to win.
- The validation split copies how the model will be used: later, new groups, or rare classes.
- Everything that learns from data is fitted inside the split.
- The objective is the metric you chose in your track, not whatever the library defaults to.
- Four to six hyperparameters, multiplicative ones on a log scale, ranges written down.
- The number of trials and the stopping rule are fixed before starting.
- Every run is logged with settings, metric, data reference, commit and seed.
- Finalists are compared on paired errors, resampled by day, person or group.
- The smallest gain worth having was agreed beforehand; ties go to the simpler model.
- The test set was opened once, after every choice, with the baseline beside it.
- The model is refitted on all the data allowed, with a stated tree count.
- Someone who knows the domain has read the global and single-prediction explanations.
- Error by segment is known, and the model card is filled in and signed.

## Go deeper

- [ML Atlas: Hyperparameter Tuning](https://yaksh-patel.github.io/ml-guide/#hyperparam): my own notes, with the random-against-grid argument in more depth.
- [Bergstra and Bengio, Random Search for Hyper-Parameter Optimization](https://jmlr.org/papers/v13/bergstra12a.html): the case against grid search, with the experiments.
- [Li et al., Hyperband](https://jmlr.org/papers/v18/16-558.html): why spending less on bad configurations works, and the bracket trick.
- [Cawley and Talbot, On Over-fitting in Model Selection](https://jmlr.org/papers/v11/cawley10a.html): how a search overfits its validation data.
- [Optuna's sampler guide](https://optuna.readthedocs.io/en/stable/reference/samplers/index.html): which sampler handles what, with suggested trial counts.
- [LightGBM parameter tuning](https://lightgbm.readthedocs.io/en/stable/Parameters-Tuning.html): what to change for accuracy, speed or overfitting.
- [Interpretable Machine Learning](https://christophm.github.io/interpretable-ml-book/) by Christoph Molnar: a free book on permutation importance, partial dependence, SHAP and their limits.

The full scripts behind these numbers are `parts/part09_*.py` in the
[companion repository](https://github.com/Yaksh-Patel/ds-pipeline-nyc-taxi).
