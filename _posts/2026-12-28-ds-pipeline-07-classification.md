---
title: "Part 7: Classification, from assumptions to the right metric"
date: 2026-12-28
categories: [ml-systems]
tags: [data-science-pipeline, classification, logistic-regression, model-evaluation]
series: ds-pipeline
part: 7
series_child: true
read_time: 38
math: true
excerpt: "Logistic regression's assumptions tested one by one, a real bake-off, every popular metric with its trap, then thresholds, calibration and imbalance."
---

This is the classification track, one of three you can take after
[Part 5]({{ '/blog/2026/12/28/ds-pipeline-05-features/' | relative_url }}). You arrive with a clean
training table, a split that respects time, and features that exist at the moment of
prediction. You leave with a model that gives honest probabilities, a threshold with a reason
behind it, and a metric you can defend. Predicting an amount instead? Take
[Part 6]({{ '/blog/2026/12/28/ds-pipeline-06-regression/' | relative_url }}). No labels at all? Take
[Part 8]({{ '/blog/2026/12/28/ds-pipeline-08-unsupervised/' | relative_url }}).

<aside class="in-short" aria-label="In short" markdown="1">

**In short** (April 2024, the validation month)

- The fair summary first. On known routes the model finds 52% of late trips and 32% of its flags are right. Over all trips it looks better, 63% and 38%, because rare routes are easy to flag. [Where it fails](#where-it-fails)
- The same goes for ROC AUC: 0.838 on known routes, 0.865 on all. [How much of that is the label's quirk](#how-much-of-that-is-the-labels-quirk)
- Shape mattered more than the algorithm. Logistic regression went from 0.784 to 0.845 with splines and one-hot zones. The three boosting libraries tie. [A real bake-off](#a-real-bake-off)
- Calibration made the probabilities honest: the average went from 0.080 to 0.104, when 10.2% were late. [Making the probabilities honest](#making-the-probabilities-honest)
- A threshold taken from costs, about 0.17, cost 292 per 1,000 trips against 368 at the usual 0.5, with example prices. [Choosing the threshold](#choosing-the-threshold)
- Rebalancing the classes didn't help. Doing nothing had the best PR AUC, 0.523. [Class imbalance](#class-imbalance-what-helps-and-what-harms)

</aside>

<details class="toc" markdown="1">
<summary>On this page</summary>

* toc
{:toc}

</details>

## What kind of classification

Classification predicts which group something belongs to. The kind decides the loss, the
metrics and sometimes the model.

| Kind: each row gets | Example | Usual approach |
|---|---|---|
| **Binary**: one of two classes | late or on time | one probability, one threshold |
| **Multiclass**: exactly one of several | which of four duration bands | softmax, or one model per class |
| **Multilabel**: any number of tags | an article about both tax and housing | one binary model per tag |
| **Ordinal**: one of several ordered classes | low, medium, high | ordinal logistic, or regression with cut points |

If the classes came from slicing a number ("over 30 minutes"), ask whether you should predict
the number instead. Slicing throws information away: 29 and 31 minutes become opposites, 31
and 90 become the same.

**A classifier does two jobs, and they are best kept apart.** First it estimates a
probability: this trip has a 23% chance of running late. Then somebody makes a decision: 23%
is enough to warn the passenger. The first job is statistics. The second depends on what each
mistake costs, and it can change next week without retraining anything. Most of the confusion
about metrics comes from mixing the two, so this post takes them in order.

## The example, and a label with a catch

The running example is New York yellow taxi trips. The question, asked at the moment of pickup:
**will this trip take more than 10 minutes longer than its route usually does?** "Usually" is the
median duration for that pair of zones, learned from training data only. Training is January to
March 2024, validation is April, and the test month is May, 100,000 sampled trips a month. The
metered distance and the fare don't exist yet at pickup, so they are off limits.

Every choice in this post (the model, the calibrator, the threshold) is made on April. May
appears a few times, each time marked, to show what an already fixed choice does a month later.
Nothing is tuned on it.

```python
import numpy as np
import pandas as pd
from taxi.data import splits
from taxi.features import CAT, NUM, ZonePairHistory, is_late

tr, va, te = splits()                   # Jan-Mar, April, May 2024
history = ZonePairHistory().fit(tr)     # usual minutes and miles

def label(d):
    d = history.transform(d)
    d["late"] = is_late(d)              # duration > usual + 10 minutes
    routes = pd.MultiIndex.from_frame(d[["PULocationID", "DOLocationID"]])
    d["route_known"] = routes.isin(history.pair_.index).astype(int)
    d["hour_of_week"] = d["dow"] * 24 + d["hour"]
    return d

tr, va, te = label(tr), label(va), label(te)
print([float(round(d["late"].mean(), 3)) for d in (tr, va, te)])
# [0.074, 0.101, 0.129]
```

(`taxi` is the [companion project](https://github.com/Yaksh-Patel/ds-pipeline-nyc-taxi); the full
scripts are in `parts/part07_*.py`.)

Look at the label before any model. Two things in it matter below.

**The share of late trips is not constant.** It is 7.4% in training, 10.1% in validation and
12.9% in test. There are two reasons:

- Training trips are judged against a median they helped to set, which flatters them. When I
  hold trips out, fit the route medians on the others and label the held-out ones, the training
  rate rises from 7.4% to 8.0%. So this explains about half a point.
- The rest is the calendar. Even inside training the rate climbs, from 6.2% in January to 7.2%
  in February and 8.8% in March. Traffic was slower each month.

A model fitted on training data learns "about 7 in 100". In April and May that is too low, so
its probabilities will be too low and any threshold tuned to them will drift. Calibration,
further down, is where this gets repaired.

**Some of the label is an artefact.** A route with fewer than 5 training trips has no usual time
of its own, so it borrows the pickup zone's median. That's a poor yardstick for a long, unusual
trip. These rare routes are 4.7% of April trips, 51% of them count as late, and they make up
24% of all late trips.

A model can score well just by spotting them, and that says
something about the label and nothing about traffic. In a real project I would take this back
to whoever defined the target. Here I keep it, add a `route_known` flag so the model can see
it, and report the scores for known routes separately, after the bake-off and again at the end.

## Baselines

A baseline is the score you get without a model. Classification needs at least three:

- **Always say the majority class.** This one exposes accuracy.
- **Give everyone the base rate.** Predicting 7.4% for every trip is the floor for probability
  metrics.
- **A lookup table.** Here, the past share of late trips for this hour of the week, or for this
  route.

```python
rate = tr["late"].mean()
by_hour = tr.groupby("hour_of_week")["late"].mean()
p_hour = va["hour_of_week"].map(by_hour).fillna(rate)
print((va["late"] == 0).mean())     # "always on time": 0.899
```

Saying "on time" to everybody is right 89.9% of the time in April and helps nobody. Keep that number in
mind. The hour-of-week lookup scores a ROC AUC of 0.675 and the route lookup 0.749 (ROC
AUC is defined below; 0.5 is a coin flip). A model has to beat 0.749 to be worth its upkeep.

## Logistic regression in one minute

Logistic regression is the first model to fit, because it is fast, readable, and usually gives
sensible probabilities. It draws a straight line, but in the **log-odds**. Odds are
$$p/(1-p)$$: a 20% chance is odds of 0.25. Log-odds are the logarithm of that, which stretches
probabilities onto a scale with no floor or ceiling:

$$
\log \frac{p}{1-p} = \beta_0 + \beta_1 x_1 + \dots + \beta_k x_k
\qquad\Longleftrightarrow\qquad
p = \frac{1}{1 + e^{-(\beta_0 + \beta_1 x_1 + \dots + \beta_k x_k)}}
$$

It is fitted by maximum likelihood, which is the same as minimising log loss.

Its assumptions depend on what you want from it. If you only need predictions, a broken
assumption shows up as a worse score on held-out data, and you can judge it by that. If you
will read the coefficients ("weekends cut the odds of a late trip by 42%"), the assumptions
decide whether the sentence is true.

| Assumption | If broken, the predictions | If broken, the coefficients and p-values |
|---|---|---|
| Two outcomes, labelled correctly | wrong target | wrong meaning |
| Straight lines in the log-odds | worse, at times badly | describe a shape that isn't there |
| Independent rows | mostly fine | standard errors too small |
| Features don't overlap heavily | mostly fine | unstable, hard to read |
| No separation | extreme values | infinite |
| No row dominates | slightly off | can shift |
| Enough events | overfitted | noisy, even the wrong sign |

I test them on a small model with six features, each entering as one straight line, using
`statsmodels` because it reports standard errors:

```python
import statsmodels.api as sm

def design(d):
    return sm.add_constant(pd.DataFrame({
        "usual_min_10": d["pair_median_min"] / 10,   # tens of minutes
        "usual_miles": d["pair_median_miles"],
        "hour": d["hour"],
        "weekend": d["is_weekend"],
        "night": d["is_night"],
        "new_route": 1 - d["route_known"],
    }).astype(float))

X, y = design(tr), tr["late"]
fit = sm.Logit(y, X).fit(disp=0)
print(fit.summary().tables[1])
```

## The assumptions, one by one

### 1. Straight lines in the log-odds

Each numeric feature must have a constant effect on the log-odds: going from hour 3 to hour 4
must do the same as going from 15 to 16. This is the assumption that breaks most often, and the
one that costs the most.

**Test it with a binned logit plot.** Cut the feature into groups, compute the log-odds of the
outcome in each, and look for a line.

```python
weekday = tr[tr["is_weekend"] == 0].groupby("hour")["late"].agg(["sum", "size"])
logit = np.log((weekday["sum"] + 0.5) / (weekday["size"] - weekday["sum"] + 0.5))
```

(The 0.5 keeps a group with zero events from producing an infinite value.)

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds07-logit.html %}</div>
  <figcaption>Dots are what happened in each hour. The dashed line is what the model is forced to believe if hour goes in as a plain number.</figcaption>
</figure>

The formal test is **Box–Tidwell**: add $$x \ln x$$ next to each numeric feature (shift it
first if it can be zero) and see whether the new term matters. Here all three numeric features
fail heavily, with z-scores between 17 and 31 in absolute size. With 300,000 rows almost any
curve is "significant", so use the test on small data and trust the plot and the held-out score
on large data.

**Fix it** by giving the feature a shape: a spline (a smooth curve made of joined
polynomials), bins, a log or square root, or an interaction where the shape differs between
groups. Replacing the straight lines for hour and route length with splines, and
giving weekends their own hour curve, moved April ROC AUC from 0.776 to 0.818 and log loss from
0.281 to 0.265. Same algorithm, same facts.

### 2. Independent rows

The model treats each row as separate evidence. Trips on the same day share the weather, the
closures and the parade, so 300,000 trips over 91 days carry far less information about "days"
than the row count suggests. Repeated rows per customer or per patient have the same problem.

**Test it** by asking how the data was collected; no statistic replaces that question. Then
compare ordinary standard errors with cluster-robust ones, which allow rows in the same group
to be related:

```python
def with_speed(d):                      # explained in the next section
    D = design(d).drop(columns="usual_miles")
    D["usual_mph"] = d["pair_median_miles"] / (d["pair_median_min"] / 60)
    return D

X2, day = with_speed(tr), tr["pickup_at"].dt.day_of_year
plain = sm.Logit(y, X2).fit(disp=0)
robust = sm.Logit(y, X2).fit(disp=0, cov_type="cluster", cov_kwds={"groups": day})
print((robust.bse / plain.bse).round(1))
```

Clustering by day makes the standard error of `weekend` 5.1 times larger, and of `hour`
3.3 times larger. The coefficients don't move, only the confidence. **Fix it** with
cluster-robust errors, a mixed-effects model, or generalised estimating equations (GEE). I ran
only the first here. For prediction, the fix is in the split: keep each group on one side.

### 3. No strong multicollinearity

Two features that say nearly the same thing leave the model unable to decide which deserves the
credit. A route's usual minutes and usual miles are correlated at 0.91. The **variance inflation
factor** (VIF) measures this: regress feature $$j$$ on the others, take the $$R^2_j$$, and

$$
\text{VIF}_j = \frac{1}{1 - R_j^2}
$$

A VIF of 6 means the coefficient's variance is six times what it would be with unrelated features. Above 5 or
10 is the usual alarm; both are conventions.

```python
from statsmodels.stats.outliers_influence import variance_inflation_factor

def vif(X):
    return {c: float(round(variance_inflation_factor(X.values, i), 1))
            for i, c in enumerate(X.columns) if c != "const"}

print(vif(X), vif(X2))
```

| Feature | VIF with minutes and miles | VIF with minutes and speed |
|---|---:|---:|
| usual minutes | 6.2 | 1.9 |
| usual miles | 6.1 | removed |
| usual speed | not used | 1.9 |
| hour, weekend, night, new route | 1.0 each | 1.0 each |

Fitted on each training month separately, the minutes coefficient read 0.14, 0.27, then 0.21:
hard to quote with a straight face. **Fix it** by dropping one feature, combining them, or adding
an L2 (ridge) penalty, which shares the credit out. I replaced miles with the speed they imply.
The standard error of the minutes coefficient halved, and April log loss stayed at 0.281, because
collinearity damages the explanation and leaves prediction almost alone.

### 4. No separation

If some feature value goes with only one outcome, the best coefficient is infinite. All 5
training trips that start in Staten Island were on time. Add a Staten Island flag without a
penalty and its coefficient comes out at about −16 with a standard error above 1,000: the
optimiser was walking towards minus infinity when it stopped.

**Spot it** by cross-tabulating each category against the outcome, and by looking for huge
coefficients with huge errors, or a warning about perfect separation. **Fix it** by merging rare
levels, or with a penalty: scikit-learn's default L2 penalty brings that −16 back to −1.5.
That is finite and stable, though still a strong opinion to hold about five trips, so I would
merge the level as well. When you need inference, use Firth's correction
([`logistf`](https://cran.r-project.org/package=logistf) in R; I haven't run it here). If a
feature separates the classes perfectly, check for leakage first.

Two practical notes on that penalised fit. The default `lbfgs` solver stopped after 40 steps
and reported −0.004, because five rows barely move the average loss it watches. An exact solver
(`solver="newton-cholesky"`) gave the −1.5. When one coefficient matters, tighten `tol` or
change solver and see whether it moves. And from scikit-learn 1.10 the strength of the penalty
is called `alpha`; the old `C` is deprecated, and
[the docs](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html)
give the conversion as `alpha = 1 / C`. The companion scripts use `alpha`, so they need 1.10
or later.

### 5. No row dominates

Outliers in a feature can drag a coefficient. **Cook's distance** measures how far the whole fit
moves when one row is removed; statsmodels gives it through `sm.GLM(...).fit().get_influence()`.
On a sample of 20,000 trips the largest value was 0.006, tiny next to the usual worry
level of 1. The most influential rows were real surprises, such as a late trip from JFK at 11 at night.
Dropping the top 20 still pushed the night coefficient from −1.14 to −1.30.

The other textbook rule, flag anything above $$4/n$$, marked 8% of the rows here. With a rare
outcome, most positives look unusual to it. **Fix** data errors, cap absurd values, and leave
correct surprising rows in. They are the thing you are trying to predict.

### 6. Enough events

What counts is the number of **events** (the rarer class), not rows. The old rule asks for 10
events per variable (EPV). I refitted the six-feature model on 200 small random samples at each size:

| EPV (rows) | Odds ratio, middle 90% | AUC, own rows | AUC, April |
|---|---|---:|---:|
| 3 (242) | 0.85 to 3.23 | 0.80 | 0.73 |
| 5 (404) | 1.05 to 2.69 | 0.80 | 0.75 |
| 10 (807) | 1.12 to 2.01 | 0.80 | 0.77 |
| 20 (1,615) | 1.24 to 1.83 | 0.79 | 0.77 |
| 50 (4,037) | 1.33 to 1.70 | 0.79 | 0.78 |

The odds ratio is the one for 10 more usual minutes (odds ratios are explained in the next
section; on all the training data it is 1.50). AUC is ROC AUC, on the sample's own rows and
then on April. At 3 EPV, almost 1 sample in 10 gave the coefficient the wrong sign, and the
score on its own rows overstates the April score by 0.07. Ten is no guarantee
either: van Smeden and colleagues found
[no good basis for it as a universal rule](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC5122171/).
Count parameters, not columns (a 5-level category uses 4), and penalise when events are few.

### What it does not assume

Three things people test for no reason, carried over from linear regression:

- **Normal features.** Nothing about the inputs' distribution is assumed.
- **Normal residuals.** The outcome is 0 or 1, so they can't be.
- **Constant variance.** The variance is $$p(1-p)$$ by construction, so it changes with $$p$$.

It doesn't need balanced classes either; more on that below.

## Reading the coefficients

A coefficient is a change in log-odds. Exponentiate it for an **odds ratio**: what one more unit
does to the odds, with everything else held still. From the repaired model, with day-clustered
95% intervals:

| Feature | Odds ratio | 95% interval | Average change in probability |
|---|---:|---|---:|
| 10 more usual minutes | 1.50 | 1.45 to 1.55 | +2.7 points |
| Weekend | 0.58 | 0.48 to 0.70 | −2.9 points |
| Night (22:00 to 05:59) | 0.33 | 0.29 to 0.38 | −4.9 points |
| Route with under 5 past trips | 18.2 | 16.6 to 19.9 | +41.8 points |

An odds ratio of 0.58 does not mean "42% less likely". It means 42% lower **odds**; the two
are close only when the outcome is rare. So I report the last column alongside: predict for every row with the
feature switched on, again with it off, and average the difference. Most people can use that number.

These are associations, not effects of an intervention. [ML Atlas: Linear & Logistic Regression](https://yaksh-patel.github.io/ml-guide/#linlog) has the derivation.

## The other models

| Model | How it decides | Good at, and what to watch |
|---|---|---|
| [Naive Bayes](https://yaksh-patel.github.io/ml-guide/#naivebayes) | multiplies per-feature evidence as if features were independent | Text, tiny data, speed. Watch for extreme, untrustworthy probabilities. |
| [k-nearest neighbours](https://yaksh-patel.github.io/ml-guide/#knn) | votes among the most similar rows | Small data, odd shapes. Slow to predict, and weak with many features. |
| [Support vector machine](https://yaksh-patel.github.io/ml-guide/#svm) | widest margin between classes, curved with a kernel | Medium data, many features. No native probabilities; kernels scale badly past tens of thousands of rows. |
| [Decision tree](https://yaksh-patel.github.io/ml-guide/#dtree) | a flowchart of splits | Explaining, finding interactions. Unstable and coarse. |
| [Random forest](https://yaksh-patel.github.io/ml-guide/#rf) | averages many varied trees | Strong with little tuning. Large files, probabilities pulled to the middle. |
| [Gradient boosting](https://yaksh-patel.github.io/ml-guide/#boosting) | adds small trees, each fixing the last | Most tabular problems. Overfits if left to run. |
| [Neural network](https://yaksh-patel.github.io/ml-guide/#nnflow) | layers of learned features | Text, images, audio, huge data. More tuning, more care. |

Nearest neighbours, SVMs and neural networks need their features on a common scale, and so does
logistic regression once it has a penalty. Naive Bayes and the tree-based models don't.

For text or images, start from a pretrained model and put a logistic regression on its
embeddings (the vectors it produces) before training anything bigger. With a few hundred rows,
penalised logistic regression is hard to beat.

## A real bake-off

Same training months, same facts, scored on April. The shaped logistic, the linear SVM and the
neural network get splines, one-hot zones and hour of week. The trees get raw numbers and category
codes, and the rest get scaled numbers. Settings are
sensible defaults, untuned: tuning is
[Part 9]({{ '/blog/2026/12/28/ds-pipeline-09-tuning-final-model/' | relative_url }}).

```python
import lightgbm as lgb
from sklearn.compose import ColumnTransformer
from sklearn.metrics import average_precision_score, log_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OrdinalEncoder

codes = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1,
                       encoded_missing_value=-1)
columns = ColumnTransformer([
    ("num", "passthrough", NUM + ["route_known"]),
    ("cat", codes, CAT),
])

def lgbm(**extra):
    return lgb.LGBMClassifier(
        n_estimators=300, learning_rate=0.05, num_leaves=31,
        n_jobs=2, random_state=42, verbose=-1, **extra)

model = make_pipeline(columns, lgbm()).fit(tr, tr["late"])
y, p = va["late"].to_numpy(), model.predict_proba(va)[:, 1]
print(roc_auc_score(y, p), average_precision_score(y, p), log_loss(y, p))
```

| Model | ROC AUC | PR AUC | Log loss |
|---|---:|---:|---:|
| Base rate for everyone | 0.500 | 0.101 | 0.331 |
| Lookup: hour of week | 0.675 | 0.170 | 0.314 |
| Lookup: route | 0.749 | 0.235 | 0.307 |
| Naive Bayes | 0.769 | 0.277 | 1.467 |
| Logistic, straight lines | 0.784 | 0.361 | 0.276 |
| k-nearest neighbours † | 0.817 | 0.435 | 0.260 |
| Linear SVM † | 0.827 | 0.428 | 0.266 |
| RBF SVM, approximate † | 0.832 | 0.465 | 0.260 |
| Decision tree | 0.841 | 0.491 | 0.256 |
| Logistic, splines and one-hot | 0.845 | 0.461 | 0.247 |
| Random forest | 0.857 | 0.527 | 0.235 |
| Neural network (64, 32) | 0.858 | 0.525 | 0.237 |
| CatBoost | 0.863 | 0.536 | 0.232 |
| LightGBM | 0.865 | 0.537 | 0.231 |
| XGBoost | 0.865 | 0.539 | 0.231 |

All trips. On known routes only, LightGBM's ROC AUC is 0.838: see [the next section](#how-much-of-that-is-the-labels-quirk).
The 0.776 earlier was the six-feature teaching model. The straight-line row here uses the full set of features, with zones grouped into boroughs.

The same models on the Brier score, with the time each took to fit:

| Model | Brier | Fit (s) |
|---|---:|---:|
| Base rate for everyone | 0.091 | none |
| Lookup: hour of week | 0.088 | none |
| Lookup: route | 0.087 | none |
| Naive Bayes | 0.125 | 0.4 |
| Logistic, straight lines | 0.078 | 1.0 |
| k-nearest neighbours † | 0.073 | under 0.1 |
| Linear SVM † | 0.075 | 0.7 |
| RBF SVM, approximate † | 0.073 | 14 |
| Decision tree | 0.069 | 1.0 |
| Logistic, splines and one-hot | 0.071 | 3.8 |
| Random forest | 0.067 | 18 |
| Neural network (64, 32) | 0.067 | 4.0 |
| CatBoost | 0.066 | 11 |
| LightGBM | 0.066 | 2.9 |
| XGBoost | 0.066 | 3.2 |

† Fitted on 50,000 rows, to keep the neighbour and kernel methods quick; the rest used all
300,000. The neighbours model votes among the nearest 200 rows, and the RBF (curved) SVM is a
linear SVM on an approximate kernel map. An SVM has no probabilities of its own, so both were given some by Platt scaling (explained
below). Times are from a busy laptop with two threads: compare them, don't quote them. The
neighbours model fits instantly and pays at prediction time: 6 seconds for April, against
0.8 for LightGBM.

PR AUC, log loss and Brier are defined in the next sections; higher is better for the first,
lower for the other two. What I take from the table:

- **The three boosting libraries are a tie.** To compare two models, resample whole days of
  April with replacement (a bootstrap) and look at the difference each time. XGBoost beats LightGBM by 0.0006 ROC AUC, with a 95% interval
  from −0.0001 to 0.0014. That is no evidence. I carry on with LightGBM, which was among the quickest to fit.
- **LightGBM beats the shaped logistic by 0.019**, interval 0.016 to 0.022. Real, but modest.
  If the coefficients had to be explained to a regulator, I'd take the logistic.
- **Shape is worth more than the algorithm.** Straight-line logistic scores 0.784; the same
  model with splines and one-hot zones scores 0.845.
- **One feature did what no algorithm could.** Without the `route_known` flag, the shaped logistic
  falls to 0.810 ROC AUC, and its PR AUC from 0.461 to 0.337. That flag came from
  reading the label definition. LightGBM loses only 0.005 without it, so the trees get most
  of the way there from the other columns.
- **Naive Bayes ranks passably and its log loss is a disaster**, 1.47 against a do-nothing 0.33. It counts
  overlapping features as separate evidence and becomes certain of things it shouldn't.

### How much of that is the label's quirk

Quite a lot of it, and this is the caveat to carry through the rest of the post. The
`route_known` flag used as a score by itself gets a ROC AUC of 0.607. Then score LightGBM on each
group of April trips alone:

| April trips | Late rate | ROC AUC | PR AUC |
|---|---:|---:|---:|
| All 100,000 | 0.101 | 0.865 | 0.537 |
| Known routes (95.3%) | 0.080 | 0.838 | 0.384 |
| Rare routes (4.7%) | 0.512 | 0.860 | 0.862 |

On routes where the label means what it says, ROC AUC is 0.838, so about 0.03 of the headline
comes from telling rare routes from known ones. PR AUC drops much further, from 0.537 to 0.384,
because the rare routes supplied a block of easy positives. The model still has real skill on known
routes (PR AUC 0.384 against a base rate of 0.080), but that row is the fair summary of it. The
order of the models in the bake-off is not in question; the level of the scores is.

## From probabilities to four counts

Pick a threshold, flag every trip at or above it, and each trip falls into one of four boxes.
**True positive** (TP): flagged and late. **False positive** (FP): flagged but on time, a
false alarm. **False negative** (FN): late but not flagged, a miss. **True negative** (TN):
rightly left alone. That table is the **confusion matrix**, and every threshold metric is
arithmetic on it.

<figure class="sketch sketch--wide">
  <div class="sketch-frame" data-start="0.075">{% include diagram-ds07-confusion.html %}</div>
  <figcaption>LightGBM on April, scaled to 1,000 trips. Rows give recall and specificity; columns give precision and negative predictive value.</figcaption>
</figure>

Here is one model at two thresholds: the default 0.5, and 0.18, the one with the highest F1 on April.

**The basic rates**

| Metric and formula | At 0.5 | At 0.18 |
|---|---:|---:|
| Accuracy<br>$$(TP+TN)/n$$ | 0.917 | 0.899 |
| Precision (positive predictive value)<br>$$TP/(TP+FP)$$ | 0.772 | 0.499 |
| Recall (sensitivity, true positive rate)<br>$$TP/(TP+FN)$$ | 0.249 | 0.525 |
| Specificity (true negative rate)<br>$$TN/(TN+FP)$$ | 0.992 | 0.941 |
| False positive rate (FPR)<br>$$FP/(FP+TN)$$ | 0.008 | 0.059 |
| False negative rate (miss rate)<br>$$FN/(FN+TP)$$ | 0.751 | 0.475 |
| Negative predictive value (NPV)<br>$$TN/(TN+FN)$$ | 0.922 | 0.947 |
| False discovery rate (FDR)<br>$$FP/(FP+TP)$$ | 0.228 | 0.501 |

**Accuracy** is the share of all calls that were right. At the threshold with the best F1 the model
scores 0.8993. Saying "on time" to everybody scores 0.8994. By accuracy, a model that catches
half of all late trips loses to one that catches none. Use accuracy only when the classes are
roughly balanced and both mistakes cost the same.

**Precision** answers "when it raises its hand, how often is it right?" Care about it when
acting is expensive: blocking a card, calling in a specialist. **Recall** answers "of the ones
that mattered, how many did it find?" Care about it when missing is expensive: disease
screening, safety faults. Quoted alone, either can be gamed: flag
everyone and recall is 1.

**Specificity** is recall for the negatives, and **FPR** is its complement. A low FPR sounds
better than it is when positives are rare, because it is divided by a huge pool of negatives.
**NPV** answers "when it says fine, is it fine?", and it starts high when positives are rare: here
"always on time" already has an NPV of 0.899. **FDR** is one minus precision: the share of
flags that were wrong.

**The combined scores**

| Metric and formula | At 0.5 | At 0.18 |
|---|---:|---:|
| F1<br>$$2PR/(P+R)$$ | 0.377 | 0.512 |
| F2 (recall counts more)<br>$$5PR/(4P+R)$$ | 0.288 | 0.519 |
| F0.5 (precision counts more)<br>$$1.25PR/(0.25P+R)$$ | 0.544 | 0.504 |
| Jaccard index (threat score)<br>$$TP/(TP+FP+FN)$$ | 0.232 | 0.344 |
| Balanced accuracy<br>(recall + specificity) / 2 | 0.620 | 0.733 |
| G-mean<br>$$\sqrt{\text{recall} \times \text{specificity}}$$ | 0.497 | 0.703 |

In the formulas $$P$$ is precision and $$R$$ is recall.

**F1** is the harmonic mean of precision and recall, so it is dragged towards the lower of the
two. It treats them as equally important, which is a decision about costs you may not have meant
to make, and it ignores true negatives. Its floor isn't zero: flagging every April trip scores
0.183. **F-beta** changes the balance, treating recall as $$\beta$$ times as important as precision:

$$
F_\beta = \frac{(1 + \beta^2) \, P R}{\beta^2 P + R}
$$

The **Jaccard index** counts the overlap between what was flagged and what was late, and like
F1 it ignores true negatives. It always ranks models the same way F1 does. You meet it mostly
in image segmentation (as intersection over union) and in multilabel problems.

**Balanced accuracy** averages recall over the two classes, and **G-mean** multiplies them, so
both punish a model that ignores one class. Neither notices a low precision.

**The chance-corrected ones**

| Metric and formula | At 0.5 | At 0.18 |
|---|---:|---:|
| Matthews correlation (MCC)<br>see below | 0.409 | 0.456 |
| Cohen's kappa<br>see below | 0.345 | 0.455 |

**MCC** is the correlation between predicted and actual labels, from −1 to 1, with 0 for guessing.
It uses all four boxes, and is high only when the model does well on both classes. When someone
insists on one number at a fixed threshold, this is the one I'd offer:

$$
\text{MCC} = \frac{TP \cdot TN - FP \cdot FN}{\sqrt{(TP+FP)(TP+FN)(TN+FP)(TN+FN)}}
$$

**Cohen's kappa** asks how much better the agreement is than chance: with $$p_o$$ the accuracy and
$$p_e$$ the accuracy expected from random labels with the same totals,
$$\kappa = (p_o - p_e)/(1 - p_e)$$. It was made for comparing two human labellers, and it is
still best there. Its value depends on the base rate, so don't compare it across datasets.

### Precision moves when the base rate does

Write $$\pi$$ for the share of positives. Precision is then

$$
\text{precision} = \frac{\pi \cdot \text{recall}}{\pi \cdot \text{recall} + (1 - \pi) \cdot \text{FPR}}
$$

Take the same model and the same 0.5 cut into May (a look only, nothing is chosen from it), where
12.9% of trips are late instead of 10.1%.
Recall slips from 0.249 to 0.223, yet precision *rises* from 0.772 to 0.855, helped by the
extra positives and a slightly lower FPR. So never compare precision, F1 or PR AUC between
two populations without quoting both base rates. It also explains why a model tested on a
50:50 sample disappoints in production.

## Metrics that judge the ranking

These use the scores directly, with no threshold, and ask whether late trips come out above
on-time ones.

| Metric | April | What a useless model scores |
|---|---:|---|
| ROC AUC | 0.865 | 0.5 |
| Gini | 0.729 | 0 |
| KS | 0.560 | 0 |
| PR AUC (average precision) | 0.537 | the base rate, 0.101 |
| Precision in the top 5% | 0.683 | 0.101 |
| Lift in the top 10% | 5.1 | 1 |

**ROC AUC.** The ROC curve plots recall against FPR for every possible threshold, and the area
under it has a neat meaning: the chance that a random late trip gets a higher score than a
random on-time one. I drew 200,000 random pairs to check, and the late trip won 86.4% of the time. It
doesn't depend on the base rate, which makes it good for comparing models across months. That is
also its weakness: with rare positives it can look excellent while most of what you flag is wrong.

**Gini** is the same thing rescaled, $$2 \times \text{AUC} - 1$$, so it adds nothing to ROC AUC
and is quoted where the audience is used to it. **KS** (Kolmogorov–Smirnov) is
the largest gap between recall and FPR at any threshold, which is also the largest distance
between the score distributions of the two classes; here it sits at a cut of 0.07. Both
are common in credit scoring. KS describes one point, which may not be where you
operate, so use it as a quick check of separation and not to choose between close models. (Recall minus FPR at a chosen threshold is also called Youden's J.)

**PR AUC** is the area under the curve of precision against recall. **Average precision** (AP)
is the usual way to compute it, a sum over the thresholds $$k$$ with no interpolation:

$$
\text{AP} = \sum_k (R_k - R_{k-1}) \, P_k
$$

The other way is to join the points with straight lines and take the area (the trapezoid rule,
`auc(recall, precision)` in scikit-learn). Precision does not move in straight lines between
thresholds, so that version can flatter a model, most of all on small data. Here the two
agree, 0.5372 and 0.5371. When a paper says "PR AUC", check which one it means; in this post it
is always average precision.

It ignores true negatives and concentrates on the class you care about, so I look at it first when
positives are rare. Always quote it next to the base rate: 0.537 is good against 0.101 and
would be poor against 0.5. It separated the bake-off more clearly than ROC AUC did.

**Precision at k, recall at k, lift and gain** suit a fixed capacity. Sort by score and take
the top slice. **Gain** is the share of all late trips inside it, and **lift** is its precision
divided by the base rate.

| Top slice | Precision | Gain (recall) | Lift |
|---:|---:|---:|---:|
| 1% | 0.919 | 0.091 | 9.1 |
| 5% | 0.683 | 0.340 | 6.8 |
| 10% | 0.513 | 0.510 | 5.1 |
| 20% | 0.348 | 0.691 | 3.5 |
| 50% | 0.185 | 0.919 | 1.8 |

"Check the top 10% and you'll find half of all late trips" is a sentence a manager can act on.

## Metrics that judge the probabilities

Ranking metrics can't tell whether 0.30 means 30%. Square every probability from this model and ROC AUC
stays at exactly 0.865, although all the numbers are now wrong. These two metrics notice:

$$
\text{log loss} = -\frac{1}{n} \sum_i \big[ y_i \ln p_i + (1 - y_i) \ln (1 - p_i) \big]
\qquad
\text{Brier} = \frac{1}{n} \sum_i (p_i - y_i)^2
$$

Both are **proper scoring rules**: in expectation, you get the best score only by reporting your true
belief. Squaring took log loss from 0.231 to 0.363 and Brier from 0.066 to 0.077.

**Log loss** punishes confident mistakes without limit: a 0.001 on a trip that was late costs
6.9 on its own. It is what most classifiers train on. **Brier** is a mean squared error, capped at 1 per
row, so it is calmer about outliers. Neither means much alone. Giving everyone April's
true base rate scores 0.326 and 0.090, so the model removes 29% of the log loss and 27% of
the Brier score. That second figure is called the **Brier skill score**.

```python
from sklearn import metrics as M

flag = p >= 0.18
tn, fp, fn, tp = M.confusion_matrix(y, flag).ravel()
print(M.precision_score(y, flag), M.recall_score(y, flag), M.f1_score(y, flag))
print(M.fbeta_score(y, flag, beta=2), M.balanced_accuracy_score(y, flag))
print(M.matthews_corrcoef(y, flag), M.cohen_kappa_score(y, flag))

auc = M.roc_auc_score(y, p)
fpr, tpr, cuts = M.roc_curve(y, p)
# ROC AUC, Gini, KS, average precision
print(auc, 2 * auc - 1, (tpr - fpr).max(), M.average_precision_score(y, p))
print(M.log_loss(y, p), M.brier_score_loss(y, p))

top = np.argsort(-p)[: len(p) // 10]    # then precision, gain, lift
print(y[top].mean(), y[top].sum() / y.sum(), y[top].mean() / y.mean())
```

## Which metric when

| Situation | Lead with | Also watch |
|---|---|---|
| Balanced classes, equal costs | accuracy, log loss | confusion matrix |
| Rare positives, someone reviews the flags | PR AUC, precision at your capacity | recall |
| A miss is dangerous (screening, safety) | recall at a fixed minimum precision, F2 | false alarms per day |
| Acting is expensive or intrusive | precision at a fixed minimum recall, F0.5 | recall |
| The probability feeds a calculation (price, expected loss) | log loss, Brier, reliability curve | ROC AUC |
| Comparing models across periods with different base rates | ROC AUC | calibration in each period |
| Costs of both mistakes are known | cost per 1,000 cases | how sensitive it is to the prices |
| Many classes, small ones matter | macro F1, per-class recall | confusion matrix |
| Many classes, volume matters | accuracy, weighted F1 | the worst class |
| Suggesting a shortlist | top-k accuracy | log loss |
| Ordered classes | quadratic-weighted kappa | errors of two or more steps |

My habit: choose one metric to decide on before training, two or three to watch, and write
down which is which. For this problem I select on log loss, because the threshold comes
later and needs honest probabilities, and I watch PR AUC and cost.

## Making the probabilities honest

A model is **calibrated** when the trips it calls 30% are late 30% of the time. The picture for
this is a reliability curve: sort by prediction, cut into ten equal groups, and plot the average
prediction against the share that happened. Its one-number summary is the **expected
calibration error** (ECE), the average gap over $$B$$ groups weighted by their size:

$$
\text{ECE} = \sum_{b=1}^{B} \frac{n_b}{n} \, \big\lvert \bar{y}_b - \bar{p}_b \big\rvert
$$

ECE changes with the number of bins, and a model that gives everyone the base rate scores zero,
so read it with log loss. Use it to compare versions of one model on the same rows. Its strict
relative, the maximum calibration error, reports the worst group instead of the average.

Repair takes data the model wasn't trained on. I use 1 to 15 April to fit the repair, and
16 to 30 April to judge it.

- **Platt scaling** (`sigmoid`) fits a tiny logistic regression on the model's score. Two
  parameters, works on small samples, never changes the ranking.
- **Isotonic regression** fits any rising staircase. More flexible, and the
  [scikit-learn guide](https://scikit-learn.org/stable/modules/calibration.html) suggests more
  than about 1,000 rows. It creates ties, so ROC AUC can move slightly.
- **Temperature scaling** divides the log-odds by one number, and is the usual choice for
  [neural networks](https://arxiv.org/abs/1706.04599). I haven't run it here; the other two are
  run below.

```python
from sklearn.calibration import CalibratedClassifierCV
from sklearn.frozen import FrozenEstimator

first_half = va["pickup_at"].dt.day <= 15
cal, pick = va[first_half], va[~first_half]
final = CalibratedClassifierCV(FrozenEstimator(model), method="sigmoid")
final.fit(cal, cal["late"])
q = final.predict_proba(pick)[:, 1]
```

`FrozenEstimator` says "this model is finished, only fit the calibrator".

| 16 to 30 April | Raw | Platt | Isotonic |
|---|---:|---:|---:|
| Average prediction (10.2% were late) | 0.080 | 0.104 | 0.104 |
| Log loss | 0.2372 | 0.2334 | 0.2365 |
| ECE | 0.022 | 0.007 | 0.006 |

The raw model predicts 8.0% on average in late April, when 10.2% were late: the gap
the label section predicted. Both repairs close it, and Platt has the better log loss, so I keep it.
That choice is made, on April. Now the same three versions a month later, to watch only:

| May | Raw | Platt | Isotonic |
|---|---:|---:|---:|
| Average prediction (12.9% were late) | 0.081 | 0.104 | 0.104 |
| Log loss | 0.2810 | 0.2663 | 0.2701 |
| ECE | 0.048 | 0.024 | 0.024 |

The late rate rises to 12.9%, the calibrated model still says 10.4%, and
half of the raw model's error is back. **Calibration is a property of a model and a
period.** Refit the calibrator on recent labels; it needs far less data than retraining.
[Part 13]({{ '/blog/2026/12/28/ds-pipeline-13-monitoring/' | relative_url }}) covers when.

## Choosing the threshold

0.5 is a default, not a recommendation. There are three good ways to choose, and one common one.

### From costs

Suppose a false alarm costs $$C_{FP}$$ and a miss costs $$C_{FN}$$, with correct calls free. Flagging a
trip with probability $$p$$ costs $$(1-p)\,C_{FP}$$ on average, and leaving it costs
$$p\,C_{FN}$$. Flag when the first is smaller, which happens when

$$
p \ge \frac{C_{FP}}{C_{FP} + C_{FN}}
$$

Only the ratio matters. I have no real prices for a taxi warning, so these are made up for the
example: say a needless warning costs 1 unit and an unannounced
late trip costs 5. The cut is $$1/6 \approx 0.17$$, and no search was needed, so no data was used to choose it. This works only on calibrated
probabilities, which is why the last section came first.

```python
yq, C_FP, C_FN = pick["late"].to_numpy(), 1, 5

def cost(y, p, cut):                                 # per 1,000 trips
    flag = p >= cut
    false_alarms, misses = (flag & (y == 0)).sum(), (~flag & (y == 1)).sum()
    return 1000 * (C_FP * false_alarms + C_FN * misses) / len(y)

for cut in (C_FP / (C_FP + C_FN), 0.5):
    print(round(cut, 2), round(cost(yq, q, cut)))    # 0.17 292, then 0.5 368
```

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds07-cost.html %}</div>
  <figcaption>Measured on 16 to 30 April for the calibrated model. The prices (1 and 5) are example values.</figcaption>
</figure>

On 16 to 30 April the formula's cut costs 292 units per 1,000 trips. The best cut found by
searching those same rows is 0.18, at 291, so the search buys one unit. The default 0.5 costs
368 and never warning anyone 509. At 0.17 the model flags 17% of trips, 38% of those flags are
right, and it catches 63% of the late trips.

The cut came from the prices and the calibrator from early April, so May can serve as a
check of a finished decision. There the same cut costs 327 per 1,000 trips, against 470 at 0.5
and 643 for never warning anyone; 49% of the flags are right and it catches 62% of the late
trips. The ordering holds. The levels are higher because May has more late trips, and all of
them are in example units, worth nothing outside this post.

### From capacity

If a team can check 5% of cases, sort and take the top 5%. The threshold is whatever the last one
scored, 0.34 on April for the raw model. Precision and recall in that slice are your metrics.

### From a constraint

"Recall must be at least 0.90" or "no more than one false alarm in three". Find the cuts that
satisfy it on validation data, and take the one that is best on the other measure. Leave a margin,
because the rate will move.

### From F1

The common one. It is reasonable when you have no costs and no capacity, but remember it
smuggles in a cost ratio that nobody chose. scikit-learn can run the search with cross-validation through
[`TunedThresholdClassifierCV`](https://scikit-learn.org/stable/modules/classification_threshold.html).
I haven't run that class here; the F1 cuts in this post come from a plain search over a grid.

Whichever you use, choose on validation data and store the threshold next to the model with a version.

## Class imbalance: what helps and what harms

About 1 trip in 10 is late, and the standard advice is to rebalance. I tried the popular
methods with the same LightGBM. Each treatment touches the training months only; April is
left as it came. "Tuned" means the threshold with the best F1 on 1 to 15 April, and every
score is from 16 to 30 April. The three resampling methods go to 50:50.

- **Class weights** make each positive count more in the loss.
- **Undersampling** throws negatives away. **Oversampling** repeats positives.
- **SMOTE** invents new positives between existing ones. I used `SMOTENC`, the variant that
  handles categories, from [imbalanced-learn](https://imbalanced-learn.org/stable/).
- **[Focal loss](https://arxiv.org/abs/1708.02002)** plays down easy rows so training concentrates on hard ones.

| Treatment | PR AUC | F1 at 0.5 | F1 tuned |
| --- | ---: | ---: | ---: |
| Nothing | 0.523 | 0.370 | 0.500 |
| Class weights | 0.519 | 0.431 | 0.501 |
| Undersample | 0.507 | 0.422 | 0.493 |
| Oversample | 0.517 | 0.428 | 0.498 |
| SMOTE | 0.501 | 0.435 | 0.480 |
| Focal loss | 0.522 | 0.363 | 0.493 |

Look only at "F1 at 0.5" and four of these seem like big wins. Then look at "F1 tuned". All that
rebalancing did was push scores up across a threshold nobody had chosen. Move the threshold
instead and doing nothing is as good as anything, with the best PR AUC. ROC AUC hardly moves:
0.858 for four of the six, 0.855 after undersampling and 0.848 after SMOTE.

The price of rebalancing shows in the probabilities, on the same rows, where 10.2% of trips were late:

| Treatment | Average prediction | Log loss | Log loss after Platt |
|---|---:|---:|---:|
| Nothing | 0.080 | 0.237 | 0.233 |
| Class weights | 0.333 | 0.439 | 0.233 |
| Undersample | 0.342 | 0.457 | 0.236 |
| Oversample | 0.333 | 0.439 | 0.234 |
| SMOTE | 0.126 | 0.243 | 0.239 |
| Focal loss | 0.238 | 0.331 | 0.234 |

The weighted model says one trip in three is late when it is one in ten, and its log loss is worse
than the 0.33 or so you get from giving every trip the base rate. SMOTE distorts least and
ranks worst. Platt scaling on held-out rows repairs all of them, which also shows the damage is to the level
of the scores and not to their order.

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds07-reliability.html %}</div>
  <figcaption>Class weights leave the ranking alone and wreck the probabilities. Platt scaling on held-out data puts them back.</figcaption>
</figure>

This isn't special to taxis. A
[simulation study of clinical risk models](https://arxiv.org/abs/2202.09101) reached the same conclusion for
logistic regression: rebalancing harmed calibration without improving ROC AUC, and moving the threshold
gave similar gains.

So, in order: pick a metric that suits rare positives, train normally, calibrate, choose the
threshold. Then, if it still falls short:

- **More positives, or better features.** Almost always the real problem.
- **Undersampling for speed.** With a hundred million rows and 0.1% positives, training on a tenth of the
  negatives is sensible. Undo it afterwards: if you kept a fraction $$r$$ of the negatives,
  the honest probability is $$p = r\,p_s / (r\,p_s - p_s + 1)$$, where $$p_s$$ is the model's output. Applied above, it brought log loss from
  0.457 back to 0.240.
- **Weights** for models that struggle to learn at all from very rare classes, neural nets in
  particular. Recalibrate afterwards.

Any resampling belongs inside the training fold only. Oversample before splitting and copies of the same row land on both sides,
and a resampled validation set no longer has the base rate you will meet. In cross-validation, put the sampler in
imbalanced-learn's own `Pipeline`, which applies it when fitting and skips it when predicting. Here the
split was by month, so I resampled the training months directly.
[ML Atlas: Imbalanced Datasets](https://yaksh-patel.github.io/ml-guide/#imbalanced) goes further.

## More than two classes

For a real example, predict which duration band a trip falls in. LightGBM on April, one model
with a softmax output (probabilities that add to 1):

| Minutes (share of trips) | Precision | Recall | F1 |
|---|---:|---:|---:|
| Under 10 (35.9%) | 0.758 | 0.841 | 0.797 |
| 10 to 20 (37.4%) | 0.671 | 0.683 | 0.677 |
| 20 to 40 (20.9%) | 0.722 | 0.613 | 0.663 |
| 40 or more (5.7%) | 0.809 | 0.604 | 0.692 |

Each class gets its own precision and recall, treating it as "this class against the rest". Then
you choose how to average:

| Average | How | F1 here | Use when |
|---|---|---:|---|
| Macro | plain mean over classes | 0.707 | every class matters equally, however small |
| Weighted | mean weighted by class size | 0.718 | the mix of cases matters |
| Micro | pool all the counts, then compute | 0.721 | you want overall correctness |

With one label per row, micro precision, recall and F1 all equal accuracy. Macro recall is the same as balanced accuracy, 0.685 here.

The other multiclass numbers: accuracy 0.721, against 0.661 for simply using the route's
usual band. MCC 0.587. **Top-2 accuracy** 0.961, the share of trips whose true band is among
the model's two favourites. ROC AUC 0.910, macro-averaged one class against the rest. Log loss
0.641, with the same formula summed over classes.

These bands are **ordered**, and plain accuracy treats calling a 45-minute trip "20 to 40" as badly as
calling it "under 10". Quadratic-weighted kappa charges by the squared distance, and gives 0.796 here.
Read the confusion matrix too: only 23 of April's 35,946 shortest trips were called "40 or more".

The taxi data has no multilabel or ordinal-regression example, so the next paragraph is advice
without numbers: I haven't run these here.

For **multilabel** problems, compute metrics per tag and average as above, add **Hamming loss** (the share of
individual tag decisions that are wrong), and set a threshold per tag. **Subset
accuracy**, every tag right at once, is very strict. For **ordinal** outcomes where you
want coefficients, statsmodels has `OrderedModel`. It adds the proportional odds assumption: each
feature shifts every cut point by the same amount. Multinomial logistic regression brings its own:
adding or removing one class must not change the odds between the others.

```python
def band(minutes):
    return pd.cut(minutes, [0, 10, 20, 40, np.inf], right=False, labels=False).to_numpy()

bands = make_pipeline(columns, lgbm()).fit(tr, band(tr["duration_min"]))
true, prob = band(va["duration_min"]), bands.predict_proba(va)
print(M.classification_report(true, prob.argmax(1), digits=3))
print(M.top_k_accuracy_score(true, prob, k=2))
print(M.roc_auc_score(true, prob, multi_class="ovr", average="macro"))
print(M.cohen_kappa_score(true, prob.argmax(1), weights="quadratic"))
```

## Cross-validation for classifiers

Cross-validation rotates which part of the data is held out, so you get several scores instead of
one. For classification, **stratify**: keep the share of positives equal in every fold. Then ask
whether rows come in groups or in time.

```python
from sklearn.model_selection import (
    StratifiedGroupKFold, StratifiedKFold, TimeSeriesSplit)

# rows are unrelated
StratifiedKFold(5, shuffle=True, random_state=42)
# related rows: pass groups=day (or customer, patient, site)
StratifiedGroupKFold(5, shuffle=True, random_state=42)
# rows sorted by time: always predict forwards
TimeSeriesSplit(5)
```

I ran LightGBM three ways on the training months, refitting the route history and the label inside
each fold. The forward scheme trained on the first 8 to 12 weeks and scored the next week.

| Split | Mean ROC AUC | Spread between folds (standard deviation) |
|---|---:|---:|
| Random, stratified | 0.869 | 0.002 |
| Grouped by day | 0.866 | 0.011 |
| Forward in time | 0.871 | 0.012 |

The averages agree, and April then came in at 0.865. The spreads don't agree: random folds suggest
the score is known to a couple of thousandths, while real days and weeks vary about five times
more. If you had used random folds to declare a 0.004 improvement, you'd have been fooled. With heavier
grouping, such as many rows per patient, the average itself becomes too optimistic.

## Where it fails

One average hides several models. This is the calibrated LightGBM at the 0.17 cut, on 16 to 30
April, the rows that neither the model nor the calibrator has seen. First what happened in each
segment against what the model expected:

| Segment | Trips | Late rate | Average prediction |
|---|---:|---:|---:|
| Known routes | 45,731 | 0.082 | 0.081 |
| Rare routes | 2,137 | 0.522 | 0.581 |
| Airport pickups | 3,774 | 0.224 | 0.245 |
| Pickups 12:00 to 17:59 | 17,346 | 0.147 | 0.146 |
| Pickups 18:00 to 23:59 | 16,448 | 0.062 | 0.056 |
| Brooklyn pickups | 575 | 0.297 | 0.376 |

Then how well it did there:

| Segment | ROC AUC | Precision | Recall |
|---|---:|---:|---:|
| Known routes | 0.830 | 0.319 | 0.519 |
| Rare routes | 0.865 | 0.593 | 0.991 |
| Airport pickups | 0.836 | 0.390 | 0.917 |
| Pickups 12:00 to 17:59 | 0.829 | 0.380 | 0.683 |
| Pickups 18:00 to 23:59 | 0.852 | 0.450 | 0.428 |
| Brooklyn pickups | 0.843 | 0.386 | 0.947 |

- **Rare routes flatter the total.** Almost all of them get flagged, and nearly every late one is
  caught. On known routes, where the label means what it says, recall is 0.52 and precision 0.32,
  against 0.63 and 0.38 overall. Those are the honest headline.
- **Rare routes and Brooklyn are over-predicted,** by 6 and 8 points. Brooklyn is only 575 trips,
  so I would check it on more data before acting.
- **One threshold gives very different recall by group:** 0.43 in the evening, 0.92 at airports.

A month later the same table has one new entry. In May 36.3% of airport pickups were late and the
model expected 24.4%, a gap of 12 points that late April (22.4% against 24.5%) gave no sign of.
The airport late rate had been climbing all along: 13.6%, 17.5% and 22.7% in the three training
months. That is drift, and the job of
[Part 13]({{ '/blog/2026/12/28/ds-pipeline-13-monitoring/' | relative_url }}); I note it and
change nothing because of it. On known routes May's recall is 0.54, against 0.62 overall.

When segments are groups of people, that last point becomes a fairness question. Compare selection
rate, recall, FPR and calibration by group, and decide with the people affected which gap matters most,
because when base rates differ you generally can't equalise them all.
[Fairlearn](https://fairlearn.org/) computes them, and
[ML Atlas: Responsible AI & Fairness](https://yaksh-patel.github.io/ml-guide/#responsibleai)
explains the trade-offs. Finally, read 50 of the model's most confident mistakes by hand:
they are where new features come from.

## What goes to Part 9

Take these into [Part 9]({{ '/blog/2026/12/28/ds-pipeline-09-tuning-final-model/' | relative_url }}), where the tracks rejoin:

- two or three finalists: here LightGBM, with the shaped logistic as the readable fallback;
- the one metric that decides (log loss) and those you watch;
- the splits, including which slice is for calibration and which for the threshold;
- the calibrator and the threshold, treated as parts of the model;
- the segment table, to be repeated on the final version.

From Part 9 on, the worked example is the trip-duration model. The steps are the same for a
classifier, with one addition everywhere: ship, version and monitor the calibrator and
threshold along with the weights.

## Mistakes I'd watch for

1. **Reporting accuracy on rare positives.** 89.9% here is the score for doing nothing.
2. **Calling `predict()` and stopping there.** It applies 0.5. Use `predict_proba` and your own cut.
3. **Fitting the calibrator or the threshold on training rows.** The model has seen those answers,
   so its scores there are too confident.
4. **Rebalancing, then using the output as a probability.** Fine for sorting; wrong in any sum.
5. **Resampling the validation or test set.** Every precision you report will be fiction.
6. **Reading an odds ratio as a change in probability.**
7. **Trusting standard errors on grouped rows.** Here they were up to 5 times too small.
8. **Celebrating a ROC AUC of 0.99.** On ordinary business data, look for leakage first.

## Checklist

- The kind of classification is named, and slicing a number into classes was a deliberate choice.
- The label was checked for artefacts, and its rate written down for each split.
- Majority, base-rate and lookup baselines are recorded.
- Numeric features were plotted against the log-odds before going into a linear model.
- VIF, separation, influence and events per variable were checked if coefficients will be read.
- Standard errors match how the data was collected.
- The deciding metric was chosen before the bake-off.
- Folds are stratified, and grouped or ordered in time where rows are related.
- Model differences come with an interval.
- Probabilities were calibrated on held-out rows with the real base rate.
- The threshold comes from costs, capacity or a stated constraint, and is stored with a version.
- Results are broken down by segment, including the groups who bear the mistakes.
- Nothing was chosen on the test month, and every look at it is marked as one.

## Go deeper

- [scikit-learn: metrics and scoring](https://scikit-learn.org/stable/modules/model_evaluation.html):
  the exact definition behind every function used here.
- [scikit-learn: tuning the decision threshold](https://scikit-learn.org/stable/modules/classification_threshold.html):
  separating the probability from the decision, in code.
- [Saito and Rehmsmeier on precision-recall and ROC](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0118432):
  why the PR plot tells you more when positives are rare.
- [ML Atlas: Confusion Matrix & ROC](https://yaksh-patel.github.io/ml-guide/#confusion): slide a
  threshold and watch the four counts move.
- [ML Atlas: Calibration](https://yaksh-patel.github.io/ml-guide/#calibration): more on reliability curves and their repairs.
- [ML Atlas: Loss Functions](https://yaksh-patel.github.io/ml-guide/#loss): what each classifier minimises while it trains.
