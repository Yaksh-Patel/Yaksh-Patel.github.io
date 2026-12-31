---
title: "Part 6: Regression, from assumptions to honest intervals"
date: 2026-12-28
categories: [ml-systems]
tags: [data-science-pipeline, regression, linear-models, evaluation-metrics]
series: ds-pipeline
part: 6
series_child: true
read_time: 37
math: true
excerpt: "Every linear regression assumption tested on real taxi data, sixteen models on the same split, the metrics and how each one misleads, and intervals that hold."
---

This is the regression track: the target is a number. If your target is a category, read
[Part 7]({{ '/blog/2026/12/28/ds-pipeline-07-classification/' | relative_url }}) instead.
If you have no target at all, read [Part 8]({{ '/blog/2026/12/28/ds-pipeline-08-unsupervised/' | relative_url }}).

Coming in, you have a clean table, a split made before anything was fitted
([Part 4]({{ '/blog/2026/12/28/ds-pipeline-04-eda-preprocessing/' | relative_url }}))
and a set of features ([Part 5]({{ '/blog/2026/12/28/ds-pipeline-05-features/' | relative_url }})).

Going out, you will have a model family you can defend, a metric that matches the decision,
an idea of where the model fails, and a prediction interval to go with each prediction.

The running example is New York yellow taxi trips: predict `duration_min`, the length of the trip
in minutes, at the moment the passenger gets in.

Training data is January to March 2024, validation is April. May is the test month, and it stays
closed for decisions until [Part 9]({{ '/blog/2026/12/28/ds-pipeline-09-tuning-final-model/' | relative_url }}).

<aside class="in-short" aria-label="In short" markdown="1">

**In short** (April 2024, the validation month; MAE in minutes)

- The route median, with no model, misses by 5.31. Ridge improves it by only 0.33. [The bake-off](#the-bake-off)
- Models that learn interactions reach about 4.1. The three boosting libraries are within 0.03 of each other. [The bake-off](#the-bake-off)
- Training on absolute error lost to squared error, 4.20 to 4.12, because April ran slower than the training months. [The bake-off](#the-bake-off)
- Stacking added nothing: 4.12, for 104 CPU seconds. [The bake-off](#the-bake-off)
- Trips on routes with no history are 9% of trips and 21% of the error. [Where the errors are](#where-the-errors-are)
- 90% intervals held 89.1% of trips with the best method. A simpler one held only 72% of the longest trips. [Prediction intervals](#prediction-intervals)

</aside>

<details class="toc" markdown="1">
<summary>On this page</summary>

* toc
{:toc}

</details>

## Is it a regression problem?

If the answer is a quantity and the distance between two answers means something, it is
regression. Being 5 minutes out is worse than being 2 minutes out, and the model should know
that. A star rating or a postcode is made of digits too, but the first is an ordered
category and the second is a label.

The shape of the target decides the loss (the penalty the model minimises while training),
so look at it before choosing a model.

| Target | Example | Sensible first choice |
|---|---|---|
| Any real number, roughly symmetric | temperature error, height | squared error |
| Positive, right-skewed | durations, prices, incomes | log of the target, or a Gamma model with a log link |
| Counts: 0, 1, 2, … | trips per hour, defects | Poisson; negative binomial if the variance is well above the mean |
| Exactly zero often, otherwise positive | rainfall, insurance claims | Tweedie, or two models: "is it zero?" then "how much?" |
| A share between 0 and 1 | occupancy, completion rate | logit-transformed target, fractional logit or beta regression |
| Cut off at a limit | sales capped by stock, time until an event not yet seen | censored regression or survival models |
| You need a high or low estimate | arrival time you can promise | quantile regression |

Taxi durations are positive with a long right tail: many ten-minute trips and a few
two-hour ones. That tail explains most of what follows.

### What your metric asks the model to predict

A model that minimises squared error learns the conditional **mean**. One that
minimises absolute error learns the conditional **median**. On skewed data those are different
numbers, so choosing a loss is choosing which question gets answered.

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds06-target.html %}</div>
  <figcaption>Every sampled JFK to Times Square trip from January to March 2024. If you could give one number for this route, each metric would pick a different one.</figcaption>
</figure>

On this route the median is 52 minutes and the mean is 54. MAPE, which divides each error by
the true value, prefers 49, because errors on short trips are divided by a small number and cost more. A
promise you want to keep nine times in ten is 71. None of these is wrong. Decide which one
your user needs, then pick the loss and the metric that ask for it.

### The log target and the bias it hides

A common move with a skewed positive target is to fit the logarithm and exponentiate the
prediction. It often helps: errors become proportional and the tail shrinks. The catch is that
the exponential of an average log is smaller than the average. On the April trips, the linear
model I build below averaged 15.03 predicted minutes after `exp`, against 16.51 in reality.

Duan's smearing estimator is the simplest repair: multiply by the average of the
exponentiated training residuals.

$$
\hat{y} = \exp(\hat{z}) \cdot \frac{1}{n}\sum_{i=1}^{n} \exp(e_i), \qquad e_i = \ln y_i - \hat{z}_i
$$

The factor was 1.108 here, and it moved the average prediction to 16.65. It improved RMSE from 8.31
to 8.24 and made MAE worse, 5.09 to 5.19. That is the mean and the median again: the uncorrected
prediction is close to a median, which is what MAE wants. Correct for the bias when totals
matter (revenue, demand, fuel). Skip it when the typical case matters.

## Baselines first

A baseline is the score you get without a model. With no baseline, "MAE of 4 minutes" means
nothing. MAE, the mean absolute error, is the average size of the miss, and it is the headline
metric in this series because "minutes wrong on average" needs no explanation.

Scored on April 2024, with everything learned from the same 100,000 training trips:

| Baseline | April MAE (min) | April RMSE (min) |
|---|---|---|
| Overall mean of the training trips | 8.92 | 13.12 |
| Overall median | 8.68 | 13.79 |
| Median of this pickup and drop-off pair | 5.31 | 9.02 |

The third is the one to beat. It is a lookup table with no machine learning, and it removes
more than a third of the error.

A note if you arrive from another part. This track learns everything from a 100,000-trip sample
of the training months, so that sixteen models finish in minutes. The rest of the series quotes
the same lookup at 4.97, learned from all 300,000 training trips and scored on the same April
trips: more trips give more routes a history of their own and steadier medians. Inside this
part, 5.31 is the bar, because every model here saw the same 100,000 trips.

The mean wins on RMSE and the median wins on MAE, as the previous section said they would.

## What linear regression assumes

Linear regression predicts a weighted sum of the features:

$$
y_i = \beta_0 + \beta_1 x_{i1} + \dots + \beta_p x_{ip} + \varepsilon_i
$$

Ordinary least squares (OLS) picks the coefficients $$\beta$$ that minimise the sum of
squared residuals, a residual being actual minus predicted. The "assumptions of linear
regression" are usually recited as one list that is either met or broken. It is more useful to ask
what you want from the model, because there are two different jobs:

- **Prediction**: you want $$\hat{y}$$ to be close on new rows. You can measure that directly on held-out data.
- **Inference**: you want to read the coefficients. "A weekday daytime pickup adds 4 minutes, give or take." You can't check that on held-out data, so it rests on the assumptions.

A **standard error** below is the expected wobble in a coefficient if you repeated the study
on fresh data. The p-value and the confidence interval are both computed from it.

| Assumption | If it fails: predictions | Coefficients and their standard errors |
|---|---|---|
| Linearity | biased in places | coefficients describe the wrong shape; errors and p-values misleading |
| Independent errors | usually fine, but a random split scores too well | coefficients usually fine; errors wrong, often far too small |
| Constant variance | point fine, intervals wrong | coefficients fine; errors wrong until you use robust ones |
| Normal errors | point fine, intervals wrong | coefficients fine; errors and p-values off in small samples only |
| No perfect collinearity | fine while the pattern holds | no unique coefficients, so no errors either |
| Strong (imperfect) collinearity | fine while the pattern holds | coefficients unstable, signs can flip; errors large, and honestly so |
| Exogeneity | fine while the world stays the same | coefficients biased, no causal reading; errors precise about the wrong number |
| No dominating points | can be bent everywhere | both can be bent |

If you only predict, linearity, leakage and a sound split are most of your worry. If anyone will act
on a coefficient, you need every row.

## The assumptions, one by one

### The model on the table

To avoid a trip helping to compute its own "usual distance", I learn the route history on
January and February and fit the regression on 20,000 trips from March.
`ZonePairHistory` is the transformer from Part 5: for each pair of zones it stores the median
minutes and median miles, and falls back to the pickup zone when a pair has fewer than 5 trips.

```python
import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from taxi.data import load
from taxi.features import ZonePairHistory

history = ZonePairHistory().fit(load(["2024-01", "2024-02"]))

def add_columns(d):
    d = history.transform(d)
    d["miles"] = d["pair_median_miles"]    # usual miles of the route
    # busy: weekdays, 07:00 to 18:59
    d["busy"] = ((d["dow"] < 5) & d["hour"].between(7, 18)).astype(int)
    d["pax"] = d["passenger_count"].fillna(1)
    pairs = d.set_index(["PULocationID", "DOLocationID"]).index
    d["known_route"] = pairs.isin(history.pair_.index).astype(int)
    return d

march, april = add_columns(load(["2024-03"])), add_columns(load(["2024-04"]))
d = march.sample(20_000, random_state=42).sort_values("pickup_at").reset_index(drop=True)

FORMULA = "duration_min ~ miles + busy + is_night + is_weekend + pax"
ols = smf.ols(FORMULA, d).fit()
print(ols.summary())
```

| Term | Coefficient, minutes (standard error) | 95% interval |
|---|---|---|
| Intercept | 6.76 (0.19) | 6.39 to 7.12 |
| miles | 2.35 (0.016) | 2.32 to 2.38 |
| busy | 4.01 (0.18) | 3.66 to 4.36 |
| is_night | −1.18 (0.19) | −1.54 to −0.81 |
| is_weekend | 1.37 (0.18) | 1.02 to 1.71 |
| pax | 0.13 (0.08) | −0.03 to 0.29 |

R², the share of variance explained, is 0.51. It reads well: 6.8 minutes to start, 2.35
minutes a mile, 4 more in weekday daytime. Several of those numbers are less certain than the
table says. Four of the checks fit on one sheet.

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds06-residuals.html %}</div>
  <figcaption>Residual checks from this model. Dashed grey is what each picture would look like if the assumption held.</figcaption>
</figure>

### 1. Linearity

**What it says.** Each feature adds a straight-line effect, once the others are accounted for.
It is linear in the coefficients: a feature may be a log, a square or a spline, and the model is still linear.

**How to test it.** Plot residuals against each feature and against the fitted values. A flat
cloud around zero is good; a bend is not. For a big dataset, average the residuals in bands,
because 20,000 dots hide a curve.

```python
band = pd.qcut(d["miles"], 10)
print(d.assign(resid=ols.resid).groupby(band, observed=True)["resid"].agg(["mean", "std"]))
```

The shortest routes average −4.3 minutes, routes near five miles average +4.2, and the longest
drop back to −2.0. One straight line can't describe both a crawl through Midtown and a
motorway to JFK. A *partial residual plot* (`sm.graphics.plot_ccpr(ols, "miles")`) adds the
feature's own effect back in, so you see the curve the model should have drawn. The Ramsey
RESET test does it formally by adding the squared predictions as a feature: here F = 329, a clear rejection.

**How to fix it.** Transform the feature (log miles), add a polynomial, or use a spline, which is a
smooth curve built from short polynomial pieces. You can also add a missing interaction.
A spline on miles lifted R² from 0.51 to 0.56 and cut the April MAE from 5.95 to 5.42, with one change to the formula:

```python
SPLINE = FORMULA.replace("miles +", "cr(miles, df=5, constraints='center') +")
spline = smf.ols(SPLINE, d).fit()
```

Fix linearity first. A wrong shape can fake failures of the other checks.

### 2. Independent errors

**What it says.** Knowing one row's error tells you nothing about another's. Repeated
customers, patients in the same hospital, sensors on the same machine and consecutive days all break it.

**How to test it.** For rows ordered in time, the Durbin–Watson statistic compares neighbouring residuals:

$$
DW = \frac{\sum_{t=2}^{n}(e_t - e_{t-1})^2}{\sum_{t=1}^{n} e_t^2} \approx 2(1 - \hat{\rho})
$$

where $$\hat{\rho}$$ is the correlation between one residual and the next. About 2 is good;
towards 0 means positive correlation. Mine is 1.92 in pickup order, which looks harmless. It is
the wrong test for this data. Consecutive pickups are in different parts of the city, but
trips from the same zone share its traffic, its one-way streets and its errors in the
history feature. So ask what your groups are, and let the errors be correlated within them:

```python
for col in ("clock_hour", "PULocationID"):
    groups = pd.factorize(d.assign(clock_hour=d["pickup_at"].dt.floor("h"))[col])[0]
    clustered = smf.ols(FORMULA, d).fit(cov_type="cluster", cov_kwds={"groups": groups})
    print(col, clustered.bse.round(3).to_dict())
```

| Standard error, minutes | miles | busy | is_weekend |
|---|---|---|---|
| Textbook | 0.016 | 0.18 | 0.18 |
| Robust (HC3) | 0.027 | 0.16 | 0.15 |
| Clustered by hour | 0.037 | 0.24 | 0.23 |
| Clustered by pickup zone | 0.114 | 0.58 | 0.24 |

The robust row is explained under the next check. The miles coefficient hasn't moved. Clustered by
zone, its uncertainty is seven times what the default output claims.
20,000 trips from 185 zones carry far less information about geography than 20,000 unrelated trips would.

**How to fix it.** Clustered standard errors when you have many groups (a common rule of thumb
is at least 30 to 50). A mixed-effects model if you care about the groups themselves. For
time series, add lags or use Newey–West errors. And whatever the
model, keep each group on one side of the validation split if you will predict for new groups.

### 3. Constant variance

**What it says.** The errors have the same spread everywhere. The technical name is
homoscedasticity, and its failure is heteroscedasticity. A trip that usually takes 5 minutes
can't go wrong by 40 very often; one that takes 60 can.

**How to test it.** Look for a fan in the residual plot. Breusch–Pagan regresses the squared residuals on the
features; White's test adds squares and interactions.

```python
from statsmodels.stats.diagnostic import het_breuschpagan, het_white

lm, p, _, _ = het_breuschpagan(ols.resid, ols.model.exog)
print(round(lm, 1), p)
```

The statistic is 300 (White's version gives 311) and p is effectively zero. The spread itself tells you more: the residual standard deviation is 5.9
minutes for the fifth of trips predicted shortest and 12.9 for the fifth predicted longest.
Be careful with the p-value in both directions. With 20,000 rows a trivial fan is "significant".
With 100 rows the test caught this very real one in only 38% of 200 repeated samples.

**How to fix it.** The coefficients are still unbiased, so the cheap repair is to replace the
standard errors. HC3 "robust" errors estimate the spread row by row, and I'd use them by default:

```python
robust = ols.get_robustcov_results("HC3")
```

Does it matter? I took the coefficient from all 100,000 March trips as the truth, drew 1,000
small samples, and counted how often the 95% interval for miles contained it.

| Sample size | Textbook interval | HC3 interval |
|---|---|---|
| 50 | 77% | 92% |
| 200 | 76% | 92% |
| 2,000 | 77% | 95% |

The textbook interval is wrong about a quarter of the time, and more data does nothing for it.

The other repairs change the model. Weighted least squares (WLS) gives noisy rows less weight.
A log target helps when the spread grows with the level. When I weighted by estimated variance
the miles coefficient moved from 2.35 to 2.55. With a correct shape, OLS and WLS estimate the same thing, so a jump
like that is another sign that the straight line is wrong.

### 4. Normal errors

**What it says.** The *errors* follow a bell curve. It says nothing about the features, and nothing about the raw target.

**How to test it.** A Q–Q plot sets the residuals' quantiles against those of a normal curve; a straight
line is a pass. Mine has skewness 3.0 (normal: 0) and kurtosis 27 (normal: 3). The top one in a
thousand residuals is 8.6 standard deviations out, where a normal curve expects 3.1. Jarque–Bera
and Shapiro–Wilk turn this into a p-value, which at this sample size only tells you that you have a lot of data.

**When it doesn't matter.** For the coefficients and their intervals in a moderately large sample. The central limit theorem makes the
estimates close to normal even when the errors aren't. In the table above, HC3 reached 95%
at 2,000 rows with these badly non-normal errors.

**When it matters.** Small samples, and prediction intervals for a single new row, which use
the bell curve directly. The usual 95% OLS interval did cover 95.5% of April trips, and that is
an accident of averaging: 98% of the shortest fifth and 87% of the longest. For 80% of trips
its lower end was below zero minutes. The section on intervals does this properly.

**How to fix it.** A log or Box–Cox transform, a GLM with a suitable distribution, a bootstrap
for the intervals, or a quantile or conformal interval.

### 5. Multicollinearity

**What it says.** The formal assumption is only that no feature is an exact linear combination
of others. Include miles and exact kilometres, or a dummy for every weekday plus an
intercept (the "dummy variable trap"), and infinitely many coefficient sets fit equally well. Some libraries refuse, and others quietly return one of them.

Strong but imperfect correlation breaks no assumption. It is a shortage of information. If
long routes are always slow routes, the data can't say which of the two costs the minutes.

**How to test it.** Pairwise correlations miss combinations of three or more features, so use the
**variance inflation factor**. Regress feature $$j$$ on all the others, take that $$R_j^2$$, and

$$
\mathrm{VIF}_j = \frac{1}{1 - R_j^2}
$$

A VIF of 7 means the coefficient's variance is 7 times what it would be if the feature were
uncorrelated with the rest, so its standard error is $$\sqrt{7} \approx 2.6$$ times larger.
Cut-offs of 5 or 10 are conventions. Include the constant when you compute it, or the numbers are wrong.

```python
from statsmodels.stats.outliers_influence import variance_inflation_factor

def vif_table(data, cols):
    M = sm.add_constant(data[cols]).to_numpy(float)
    return {c: round(float(variance_inflation_factor(M, i + 1)), 2)
            for i, c in enumerate(cols)}

BASE = ["miles", "busy", "is_night", "is_weekend", "pax"]
WIDE = ["miles", "pair_median_min", "pu_median_min", "do_median_min"] + BASE[1:]
print(vif_table(d, BASE))
print(vif_table(d, WIDE))
```

In the small model nothing is inflated: miles 1.00, busy 1.92, is_weekend 1.62, is_night 1.24, pax 1.01.
Those last four stay where they are in every model below. Adding the three history features changes the picture
for miles, and dropping miles restores it.

| Feature | VIF with history features | VIF after dropping miles |
|---|---|---|
| miles | 7.05 | – |
| pair_median_min | 5.52 | 2.17 |
| pu_median_min | 2.28 | 1.83 |
| do_median_min | 1.37 | 1.31 |

Usual miles and usual minutes correlate at 0.90. With both in the model, the miles
coefficient falls from 2.35 to 0.18. Neither is a mistake: the first is "minutes per extra
mile", the second is "minutes per extra mile *between two routes that usually take equally long*",
which is a strange question. That change of meaning catches more people than the wobble does.

The *condition number* gives one figure for the whole feature matrix: the ratio of its largest to its smallest
singular value. Standardise the columns first, or it mostly reports your units. The usual
alarm is about 30. The wide model scores 5.7, so its collinearity is noticeable and far from severe. Add
kilometres rounded to whole numbers next to miles and it becomes 59.5, with a VIF of 471.

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds06-collinear.html %}</div>
  <figcaption>Left: two correlated features trade minutes between them from sample to sample. Right: what each extra correlated feature does to the miles coefficient.</figcaption>
</figure>

**How to fix it.** First ask whether you need to. For prediction, usually not: the wide model and the
one with kilometres both score 5.03 on April. The danger is only that the correlation may break
in production. For inference:

- **Drop one**, by meaning. Without miles, R² goes from 0.6052 to 0.6048, and every VIF is under 2.2.
- **Combine them.** Miles and minutes become usual speed plus usual minutes, and the highest VIF is 2.4.
- **Use ridge regression** (below) to share the effect between them. Its coefficients are deliberately biased, so don't put ordinary p-values on them.
- **Get data that separates them**, such as long fast routes and short slow ones.

Leave it alone when the collinear columns are only controls and the coefficient you care about has a low VIF, or when
the VIF comes from a feature and its own square.

### 6. Exogeneity

**What it says.** The errors are unrelated to the features. In practice, nothing that affects the
target and moves with a feature has been left out, the target doesn't cause the feature, and the
feature isn't measured with a lot of noise. It is the assumption behind every causal reading.

**How to test it.** From the residuals alone, you can't. OLS makes the residuals uncorrelated with the
features by construction. Finding out takes subject knowledge. An example where I can add the missing variable:

```python
# Newark, JFK, LaGuardia
d["airport"] = d["PULocationID"].isin([1, 132, 138]).astype(int)
print(smf.ols("duration_min ~ airport", d).fit().params["airport"])
print(smf.ols("duration_min ~ airport + miles", d).fit().params["airport"])
```

Airport pickups take 22.7 minutes longer. Hold the usual miles constant and they take 6.4 minutes
*less*. The first interval was 22.0 to 23.3, tight and useless as an answer to
"do airports cause delay?", because airport routes average 13.3 miles and the others 2.3. More
rows would only have made it more confident.

**How to fix it.** Think about what causes what before fitting, control for the common causes,
and avoid controlling for things that happen *after* the feature you are studying. If it matters, run an
experiment or use a causal design ([ML Atlas: Causal Inference](https://yaksh-patel.github.io/ml-guide/#causal)).
For prediction this assumption is irrelevant until the hidden cause changes; then the model
drifts, which is [Part 13]({{ '/blog/2026/12/28/ds-pipeline-13-monitoring/' | relative_url }}).

### 7. Influential points

Strictly this is a diagnostic and not an assumption. **Leverage** says how unusual a row's
features are. A large residual says how unusual its target is. **Cook's distance** combines
them: how far would all the predictions move if this row were deleted?

$$
D_i = \frac{e_i^2}{k \, s^2} \cdot \frac{h_{ii}}{(1 - h_{ii})^2}
$$

with $$h_{ii}$$ the leverage, $$k$$ the number of coefficients and $$s^2$$ the residual variance.
Above 1 is alarming. The other rule, $$4/n$$, is a "have a look" threshold: it flags 5.4% of my rows.

```python
infl = ols.get_influence()
d["cook"], d["leverage"] = infl.cooks_distance[0], infl.hat_matrix_diag
look = ["pu_zone", "do_borough", "miles", "trip_distance", "duration_min", "known_route"]
print(d.nlargest(12, "cook")[look])
```

The largest distance is 0.019, so no single trip bends the line. The list was still the most
useful output of the section.

One row says a Flatiron to Queens trip is usually 1.45 miles; the meter
read 17.25. The pair was too rare to have a history, so the feature fell back to the
typical distance of *any* Flatiron trip. Of the 200 most influential rows, 32% are on routes like
that, against 6% overall, and the model is 12.4 minutes short on them on average. They also
explain the odd wide bar in the fan above: take them out and that band's spread drops from 11.7 minutes to 5.9. That is a
flaw in a feature, and it would have stayed invisible in an average score.

**How to fix it.** Look at the rows. Correct errors, model what is real (here a `known_route` flag), and
use robust regression (Huber) if a few wild values remain. Deleting points because they
don't fit removes the evidence.

### After the repairs

A log target, a spline on log miles, the `known_route` flag and errors clustered by zone:

```python
FIXED = ("np.log(duration_min) ~ cr(np.log(miles), df=5, constraints='center')"
         " + known_route + busy + is_night + is_weekend + pax")
zone = pd.factorize(d["PULocationID"])[0]
fixed = smf.ols(FIXED, d).fit(cov_type="cluster", cov_kwds={"groups": zone})

effects = 100 * (np.exp(fixed.params[["busy", "is_night", "is_weekend"]]) - 1)
smear = np.exp(fixed.resid).mean()    # Duan's factor, for means
minutes = np.exp(fixed.predict(april)) * smear
```

| Check | Before | After |
|---|---|---|
| Skewness of residuals | 3.0 | −0.2 |
| Kurtosis (normal is 3) | 27 | 5.2 |
| Residual spread, longest over shortest fifth | 2.2 | 0.84 |
| April MAE, minutes | 5.95 | 5.09 (without smearing) |

Effects are now percentages of the typical trip: weekday daytime adds 27% (23% to 30%),
a weekend 8% (6% to 10%), and night takes off 9% (6% to 11%). The tails are still heavier than normal
and the variance now shrinks slightly with length. It isn't perfect. It is a model I would let someone quote.

The Atlas has the algebra behind all this: [ML Atlas: Linear & Logistic Regression](https://yaksh-patel.github.io/ml-guide/#linlog).

## The rest of the models

### Ridge, lasso and elastic net

With many features, OLS starts fitting noise. Regularisation adds a price for large coefficients:

$$
\min_{\beta} \; \sum_i (y_i - \hat{y}_i)^2 + \lambda \left[ \alpha \sum_j \lvert\beta_j\rvert + (1 - \alpha) \sum_j \beta_j^2 \right]
$$

- **Ridge** ($$\alpha = 0$$) shrinks everything smoothly and splits the effect between correlated features. My default for a linear predictor.
- **Lasso** ($$\alpha = 1$$) sets some coefficients to exactly zero, so it also selects. Among correlated features it keeps one more or less arbitrarily.
- **Elastic net** mixes the two, and is steadier than lasso when features come in correlated groups.

Scale the features first, since the penalty can't tell a small effect from a large unit, and
don't penalise the intercept. Choose $$\lambda$$ by cross-validation. scikit-learn names these
differently: its `alpha` is the strength $$\lambda$$ here, and its `l1_ratio` is the mix. More in
[ML Atlas: Regularization](https://yaksh-patel.github.io/ml-guide/#reg).

### GLMs, splines and GAMs

A **generalised linear model** (GLM) keeps the weighted sum, adds a link function between it and the mean, and lets you
name the error distribution. A Gamma model with a log link suits durations: spread proportional to the mean,
multiplicative effects, and no smearing step because it models the mean directly. Poisson
does the same for counts and Tweedie for zero-heavy amounts. A **GAM** (generalised additive
model) is a sum of smooth curves, one per feature. It is the best choice I know when
you must show people a picture of each effect and the effects aren't straight.

### Neighbours, kernels, trees and nets

| Family | How it predicts | Good at, and what to watch |
|---|---|---|
| k nearest neighbours | average of the most similar rows | Good at smooth, low-dimensional data. Watch: slow to predict, needs scaling, weak with many columns. |
| Support vector regression | a smooth function that ignores errors below a set size | Good at small, clean data. Watch: cost climbs steeply past tens of thousands of rows. |
| Decision tree | average of the leaf a row falls in | Good at readable rules. Watch: unstable on its own. |
| Random forest | average of many varied deep trees | Good at a strong result with little tuning. Watch: large on disk. |
| Gradient boosting | trees added one at a time, each fixing the last | Good at tabular data, mixed types, missing values. Watch: needs early stopping and tuning. |
| Neural net | layers of weighted sums | Good at huge data, text, images, many id columns. Watch: scaling, tuning, variance between runs. |
| Stacking | a small model on top of several | Good at squeezing out a last bit. Watch: several models to run and maintain. |

None of the tree models extrapolate: their prediction is built from training averages, so a trip
longer than any seen, or a rising trend, is flattened. A linear model does extrapolate, sometimes absurdly.

XGBoost, LightGBM and CatBoost are three implementations of gradient boosting. LightGBM grows the
most promising leaf first and is usually quick. CatBoost has the most careful treatment of
categories. XGBoost is the oldest of the three and runs nearly everywhere. See
[ML Atlas: XGBoost, LightGBM & CatBoost](https://yaksh-patel.github.io/ml-guide/#xgb).

## The bake-off

Same 100,000 training trips, same features, same April validation month. No tuning beyond
sensible defaults. History features and encoders are fitted inside each pipeline, so nothing leaks.
Preparation differs by family: scaled and one-hot encoded for the linear models, plain
integers for the trees.

```python
import lightgbm as lgb
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler
from taxi.data import splits
from taxi.features import CAT, NUM

train, valid, _ = splits()                       # the test month stays closed
train = train.sample(100_000, random_state=42).sort_values("pickup_at").reset_index(drop=True)
y, y_va = train["duration_min"], valid["duration_min"]

scale = make_pipeline(SimpleImputer(strategy="median"), StandardScaler())
one_hot = OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=50)
codes = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1, encoded_missing_value=-1)
smooth = [c for c in NUM if c not in ("hour", "dow")]
linear_cols = ColumnTransformer([("num", scale, smooth), ("cat", one_hot, ["hour", "dow"] + CAT)])
tree_cols = ColumnTransformer([("num", "passthrough", NUM), ("cat", codes, CAT)])

def pipe(columns, model):
    return Pipeline([("history", ZonePairHistory()), ("columns", columns), ("model", model)])

boost = dict(n_estimators=500, learning_rate=0.05, num_leaves=63, n_jobs=2, random_state=42, verbose=-1)
models = {
    "ridge": pipe(linear_cols, Ridge(alpha=10)),
    "LightGBM, squared": pipe(tree_cols, lgb.LGBMRegressor(**boost)),
    "LightGBM, absolute": pipe(tree_cols, lgb.LGBMRegressor(objective="l1", **boost)),
}
pred = {name: m.fit(train, y).predict(valid) for name, m in models.items()}
for name, p in pred.items():
    print(name, round(mean_absolute_error(y_va, p), 2), round(root_mean_squared_error(y_va, p), 2))
```

The full script has all sixteen. Time is CPU seconds to fit, summed over threads.

| Model | April MAE (min) | April RMSE (min) | Fit (CPU s) |
|---|---|---|---|
| SVR, on 15,000 rows only | 5.46 | 8.75 | 4.6 |
| **Route median (baseline)** | 5.31 | 9.02 | – |
| Gamma GLM, log link | 5.05 | 8.48 | 0.6 |
| Lasso / elastic net | 5.01 | 8.24 | 0.4 |
| Linear regression / ridge | 4.98 | 8.17 | 0.5 / 0.2 |
| Splines + ridge | 4.96 | 8.11 | 0.5 |
| Huber regression | 4.94 | 8.41 | 6.2 |
| Decision tree | 4.52 | 7.44 | 0.5 |
| k nearest neighbours | 4.50 | 7.36 | 0.1 (14 to predict) |
| Neural net, two layers | 4.23 | 6.80 | 3.7 |
| Random forest | 4.21 | 6.92 | 25.7 |
| LightGBM, absolute error | 4.20 | 7.08 | 6.1 |
| LightGBM, squared error | 4.12 | 6.72 | 4.9 |
| XGBoost | 4.11 | 6.74 | 4.0 |
| CatBoost | 4.09 | 6.63 | 18.7 |

What I take from it:

- **The first model buys little.** Ridge beats the lookup table by 0.33 minutes. The route feature had already done the work.
- **Interactions buy the rest.** The step from about 5.0 to about 4.1 comes from models that can learn "rush hour, but only in Midtown, and only on weekdays". An additive model needs you to write that down.
- **The three boosting libraries are within 0.03 minutes**, about two seconds. Pick on speed, tooling and what your team can run.
- **SVR lost partly because it saw 15,000 rows.** That is the honest cost of the method: it doesn't scale to the rest.
- **Stacking didn't pay.** A stack of splines, forest and LightGBM scored 4.12, the same as LightGBM alone, for 104 CPU seconds. It gave the spline model a weight of zero.

One result contradicts the textbook. MAE rewards the median, so LightGBM trained on absolute error
should win on MAE, and it lost to squared error, 4.20 to 4.12. I checked three things.

The textbook holds when nothing shifts. I held out a random fifth of the 100,000 training trips, so
fitting and scoring come from the same months. Absolute error came out just ahead, 3.87 to 3.88, and
it predicted too low on 50% of the held-out trips, which is what a median does. Squared error was too
low on 43%, because on skewed data the mean sits above the median.

April did shift: its trips were slower than the training months, and every model came out low.
Absolute error was low by 1.6 minutes on average and squared error by 0.7. On April, absolute error
was too low on 55% of trips and squared error on 48%. So the model aiming at the mean
landed nearer April's median than the model aiming at the median did. That is the direction of
the shift helping one loss. A month that ran faster than the training data should do the reverse.

Slower learning may add to it. Absolute error sends the trees only the sign of each error, and with
1,500 trees in place of 500 the gap narrows from 0.07 to 0.04. One validation month can't separate
that from the shift, so I hold it loosely.

The series' final model uses absolute error with more leaves and all 300,000 rows, and reaches 3.90
on April. (The 4.10 that other parts quote for "LightGBM with default settings" is the library's own
defaults on all 300,000 rows; the 4.20 in the table above is 500 trees of 63 leaves on this track's 100,000.)

Squared error with the same settings gets 3.88. Resampling April's days, the method two
sections down, puts that gap of 0.02 between −0.02 and 0.05 minutes, and squared error wins on 17
days of 30. That is a tie, on one month, with settings that were tuned for absolute error. It is no
reason to switch the loss and no proof that the loss is right.

## Metrics, and how each one misleads

Let $$e_i = y_i - \hat{y}_i$$ over $$n$$ rows. The values are for LightGBM with squared error on April.

| Metric | Formula | Here |
|---|---|---|
| MAE | $$\frac{1}{n}\sum \lvert e_i \rvert$$ | 4.12 min |
| Median AE | median of $$\lvert e_i \rvert$$ | 2.68 min |
| MSE | $$\frac{1}{n}\sum e_i^2$$ | 45.2 min² |
| RMSE | $$\sqrt{\text{MSE}}$$ | 6.72 min |
| RMSLE | $$\sqrt{\frac{1}{n}\sum \ln^2\frac{1+y_i}{1+\hat{y}_i}}$$ | 0.344 |
| MAPE | $$\frac{100}{n}\sum \left\lvert \frac{e_i}{y_i} \right\rvert$$ | 32.3% |
| sMAPE | $$\frac{100}{n}\sum \frac{2\lvert e_i \rvert}{\lvert y_i \rvert + \lvert \hat{y}_i \rvert}$$ | 27.6% |
| WAPE | $$100\,\frac{\sum \lvert e_i \rvert}{\sum \lvert y_i \rvert}$$ | 25.0% |
| R² | $$1 - \frac{\sum e_i^2}{\sum (y_i - \bar{y})^2}$$ | 0.736 |
| Adjusted R² | $$1 - (1 - R^2)\frac{n-1}{n-p-1}$$ | 0.736 |
| Pinball, $$q = 0.9$$ | mean of $$\max(q e_i, (q-1) e_i)$$ | 2.34 |
| Gamma deviance | $$\frac{2}{n}\sum \left(\frac{e_i}{\hat{y}_i} - \ln\frac{y_i}{\hat{y}_i}\right)$$ | 0.148 |
| Poisson deviance | $$\frac{2}{n}\sum \left(y_i \ln\frac{y_i}{\hat{y}_i} - e_i\right)$$ | counts only |

Here $$p$$ is the number of features and $$\bar{y}$$ the mean of the rows being scored. Every one of
them has a job and a way of fooling you.

| Metric | Use it when | How it misleads |
|---|---|---|
| MAE | the cost of a miss grows in line with its size; the plain default | hides rare disasters; rewards the median |
| Median AE | you want the typical row and the data has junk outliers | ignores the worse half completely |
| MSE | training a model; rarely for reporting | squared units; ruled by a few rows |
| RMSE | big misses cost more than their share | reads like a typical error and isn't one |
| RMSLE | the target spans several sizes and ratios matter | gentler on predicting too high than too low |
| MAPE | someone insists on a percentage and no value is near zero | explodes near zero; rewards predicting low |
| sMAPE | an old forecasting benchmark requires it | runs 0 to 200%; not actually symmetric |
| WAPE | you need one percentage across items of different size | big items drown small ones |
| R² | comparing models on the same rows | depends on how varied the data is |
| Adjusted R² | comparing small linear models in-sample | same as R² when $$n$$ is large |
| Pinball | scoring a quantile forecast | means nothing for a mean or median forecast |
| Deviance | the target is a count or a skewed positive amount | no unit; undefined for predictions at or below zero |

Some of these need more than a cell.

**MAE and RMSE** are the working pair. RMSE is never smaller than MAE, and the gap measures how uneven the
errors are. The worst 1% of April trips contribute 37% of the squared error and 9% of the absolute error.
So an RMSE comparison is largely a contest over the worst trips. Use it when one 40-minute miss is
much worse than ten 4-minute ones. Use MAE when they are about the same.

**MAPE has a trap you can spring in one line.** I multiplied every prediction by 0.87. MAPE *improved*
from 32.3% to 29.9%. MAE got worse, 4.12 to 4.49, and the average prediction went from 0.7 to 2.7 minutes too low. An
under-prediction of a positive quantity can cost at most 100%, and an over-prediction has no
limit, so MAPE pays you to guess low. If you need a percentage, WAPE is a safer one. On short trips,
report minutes.

**R² isn't accuracy.** It compares you with predicting the mean of the *evaluation* data. It can be negative:
the training mean scores −0.006 on April, because April's mean is different. Widen the range of trips
and R² rises with no better model. Never compare it across datasets.
Adjusted R² charges for extra features. It is for in-sample comparisons of small linear models, and on
held-out data you don't need it.

**Huber loss** is squared for small errors and linear for large ones, a compromise with a threshold $$\delta$$ you choose:

$$
L_\delta(e) = \begin{cases} \tfrac{1}{2} e^2 & \lvert e \rvert \le \delta \\ \delta\left(\lvert e \rvert - \tfrac{1}{2}\delta\right) & \text{otherwise} \end{cases}
$$

It is mostly used for training. Its value (12.0 here at $$\delta = 5$$) means nothing to a stakeholder.

**Deviance** measures the distance from a perfect fit under a named distribution, and it is the natural
score for targets that aren't bell-shaped: Poisson deviance for counts, Gamma deviance for skewed positive
amounts such as durations, and Tweedie deviance for the family around them (power 0 is plain squared error,
1 is Poisson, 2 is Gamma). Gamma deviance depends only on the ratio $$y/\hat{y}$$, so being 20% out costs
the same on a short trip as on a long one.

Use the one that matches the distribution you would fit;
scikit-learn has `mean_poisson_deviance`, `mean_gamma_deviance` and `mean_tweedie_deviance`. On April it
ranks LightGBM (0.148) ahead of the Gamma GLM (0.185) and the route median (0.256). The number has no
unit, so quote it against a baseline: LightGBM's is 0.58 of the route median's. And it doesn't exist when
a prediction is zero or negative. Ridge sent 29 of the 100,000 April predictions below zero minutes, so it
has no Gamma deviance at all, which is a fair comment on using it for durations.

**MASE**, the mean absolute scaled error, is for time series: your MAE divided by the MAE of a naive forecast
("same as last period" or "same as last season") measured on the training data.

$$
\text{MASE} = \frac{\frac{1}{h}\sum_{t=T+1}^{T+h} \lvert e_t \rvert}{\frac{1}{T-m}\sum_{t=m+1}^{T} \lvert y_t - y_{t-m} \rvert}
$$

Here $$T$$ is the training length, $$h$$ the forecast horizon and $$m$$ the season length. Below 1 beats
the naive forecast, and it compares across series of different sizes. The same idea works anywhere: divide by your baseline. LightGBM's
MAE is 0.78 of the route median's, and that single number is the one I would put first in a report.

**Bias**, the mean of $$e_i = y_i - \hat{y}_i$$ (actual minus predicted), belongs next to whichever metric you choose. It was +0.69 minutes here:
trips took longer than predicted, so the model runs low. No absolute or squared metric would have told you the direction.

| Situation | Report first | Beside it |
|---|---|---|
| Cost grows in line with the error | MAE | bias |
| Large misses are disproportionately bad | RMSE | MAE, 95th percentile of the absolute error |
| Totals matter: budgets, staffing | bias, RMSE | WAPE |
| Targets span several sizes, all above zero | RMSLE, or MAE on the log scale | WAPE |
| Many time series of different scale | MASE | bias per series |
| A count or skewed amount, fitted with Poisson, Gamma or Tweedie | the matching deviance, against a baseline | MAE and bias, in real units |
| Being late costs more than being early | pinball loss at the matching quantile | coverage |
| You publish a range | coverage and average width | pinball loss at both ends |

More on the family in [ML Atlas: Evaluation Metrics](https://yaksh-patel.github.io/ml-guide/#metrics).

## Is the winner really better?

A single validation score is one draw. Two questions remain.

**Would another period agree?** Use cross-validation: fit and score several times on different cuts. Ordinary
k-fold shuffles the future into the past, so for dated data use expanding windows, always training on
earlier rows and scoring on later ones. If rows come in groups, use grouped folds.

```python
from sklearn.base import clone
from sklearn.model_selection import TimeSeriesSplit

# train is already sorted by pickup time
for past, future in TimeSeriesSplit(n_splits=5).split(train):
    m = clone(models["ridge"]).fit(train.iloc[past], y.iloc[past])
    print(round(mean_absolute_error(y.iloc[future], m.predict(train.iloc[future])), 2))
```

| Fold, earliest first | Ridge | LightGBM, squared | LightGBM, absolute |
|---|---|---|---|
| 1 | 5.35 | 4.40 | 4.44 |
| 2 | 5.03 | 4.07 | 4.15 |
| 3 | 4.87 | 3.97 | 4.00 |
| 4 | 4.92 | 4.02 | 4.10 |
| 5 | 5.03 | 4.11 | 4.16 |

The numbers are MAE in minutes. The first fold is worst because it has the least history. The folds swing by 0.4 minutes, several times the gap between the two LightGBM
versions, yet the order is the same in all five. Compare models *within* folds, never one model's good fold
with another's average.

**Is the gap bigger than the noise?** Both models saw the same trips, so work with the difference per
trip. Trips on the same day share weather and traffic, so resample whole days instead of rows.

```python
day = valid["pickup_at"].dt.day.to_numpy()
rng = np.random.default_rng(42)

def paired_by_day(a, b, draws=5000):
    diff = np.abs(y_va - pred[a]) - np.abs(y_va - pred[b])       # above zero: b is better
    g = pd.Series(diff.to_numpy()).groupby(day).agg(["sum", "size"]).to_numpy()
    pick = rng.integers(0, len(g), (draws, len(g)))              # days, with replacement
    boot = g[pick, 0].sum(1) / g[pick, 1].sum(1)
    return diff.mean(), np.percentile(boot, [2.5, 97.5])

print(paired_by_day("ridge", "LightGBM, absolute"))
```

| First minus second, April MAE | Difference in minutes (95% interval by day) | Second wins on |
|---|---|---|
| Ridge, LightGBM absolute | 0.78 (0.74 to 0.82) | 30 of 30 days |
| Random forest, LightGBM absolute | 0.01 (−0.03 to 0.05) | 15 of 30 |
| XGBoost, LightGBM squared | −0.01 (−0.02 to 0.00) | 13 of 30 |
| CatBoost, LightGBM squared | −0.03 (−0.04 to −0.02) | 3 of 30 |

Forest and absolute-error LightGBM are a tie. CatBoost's lead is real and tiny: two seconds a trip. Significant and important are separate questions. For
that lead it wants almost four times the CPU, which every tuning run would pay again. That is why the series carries LightGBM forward.
The interval covers April's days only; it can't tell you about a different season.

## Where the errors are

An average hides its parts. Cut the validation errors by anything a user would notice, and look at size, direction and
share of the total. This is LightGBM with absolute error, the loss the final model uses. First the size
and direction of the miss, in minutes (bias is actual minus predicted, so a plus means the model ran low):

| Segment | Trips | April MAE (min) | Bias (min) |
|---|---|---|---|
| Predicted under 10 min | 38,495 | 2.6 | +0.9 |
| Predicted 10–20 | 40,593 | 4.1 | +1.6 |
| Predicted 20–30 | 12,819 | 6.0 | +2.3 |
| Predicted 30–45 | 5,559 | 8.8 | +3.3 |
| Predicted over 45 | 2,534 | 11.0 | +5.0 |
| Airport pickup | 7,450 | 6.9 | +3.1 |
| Route with history | 90,906 | 3.6 | +1.3 |
| Route without history | 9,094 | 9.8 | +4.1 |

Then the same segments in relative terms: MAE as a share of the segment's average trip, and the segment's
share of all the absolute error in April.

| Segment | MAE as % of mean | Share of all error |
|---|---|---|
| Predicted under 10 min | 33% | 24% |
| Predicted 10–20 | 26% | 39% |
| Predicted 20–30 | 23% | 18% |
| Predicted 30–45 | 22% | 12% |
| Predicted over 45 | 19% | 7% |
| Airport pickup | 18% | 12% |
| Route with history | 24% | 79% |
| Route without history | 35% | 21% |

Long trips have the largest misses in minutes and the smallest in proportion, so which segment is "worst"
depends on which of the two your user feels.

The last row is the finding: 9% of trips carry 21% of the error, for the reason Cook's distance pointed to. A
better fallback (straight-line distance between zones, say) is where I would look next, before another model family.
Segment by the *prediction* or by features. Segmenting by the true value makes any model look as if it over-predicts small values and
under-predicts large ones, because that is what noise does.

Then repeat the residual checks from earlier. They apply to every model, whatever its family:
residuals against each feature (missed shape), over time (drift), by group (a missing feature), and against the prediction (a fan).

## Prediction intervals

"About 27 minutes" is less useful than "27, and nine times out of ten between 21 and 46". Keep two kinds apart: a *confidence
interval* is about the average trip, and shrinks with data; a *prediction interval* is about one new trip, and does not
shrink away, because trips differ. Users nearly always need the second.

**Quantile regression** trains one model per quantile with the pinball loss: the 5th and the 95th percentile give a
90% interval. The width adapts to each row, but nothing guarantees the coverage, which is the share of true values that land inside.

**Conformal prediction** takes any model and adds a guarantee. Hold out a calibration set, compute how wrong
the model is on it, and use a high quantile of those errors as the margin. If calibration and future rows
are exchangeable (drawn alike, order irrelevant), a 90% interval covers at least 90% of new rows. That promise
is an average over all rows, with nothing said about any one segment, and it lapses when the data moves between
calibration and use. **Conformalised quantile
regression** (CQR) applies the correction to the quantile models, for adaptive width and the guarantee together.

I fitted on January and February, calibrated on March, and checked on April:

```python
fit_on, calib, new = load(["2024-01", "2024-02"]), load(["2024-03"]), load(["2024-04"])
ALPHA = 0.10                                                    # 90% intervals

def quantile_model(q):
    m = lgb.LGBMRegressor(objective="quantile", alpha=q, **(boost | {"n_estimators": 300}))
    return pipe(clone(tree_cols), m).fit(fit_on, fit_on["duration_min"])

low, high = quantile_model(ALPHA / 2), quantile_model(1 - ALPHA / 2)
yc, yn = calib["duration_min"], new["duration_min"]

# how far outside the band is each calibration trip? (negative = inside)
score = np.maximum(low.predict(calib) - yc, yc - high.predict(calib))
n = len(score)
margin = np.quantile(score, np.ceil((n + 1) * (1 - ALPHA)) / n, method="higher")
lo, hi = low.predict(new) - margin, high.predict(new) + margin
print(round(margin, 2), ((yn >= lo) & (yn <= hi)).mean())
```

| 90% interval on April | Raw quantile | Split conformal | CQR |
|---|---|---|---|
| All trips | 86.5% | 88.8% | 89.1% |
| Shortest fifth | 88% | 97% | 92% |
| Longest fifth | 84% | 72% | 86% |
| Mean width, minutes | 14.5 | 16.4 | 15.4 |

Split conformal here is one margin around a median model, the same number of minutes either side for
every trip. The first three rows are coverage, and fifths are by predicted length.

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds06-intervals.html %}</div>
  <figcaption>April trips in five equal groups by predicted length. The black tick is the middle trip's prediction; the figure under each bar is the share of trips that really fell inside.</figcaption>
</figure>

Two lessons. Overall coverage can look healthy while the long trips, where people care most, are caught only 72% of
the time. So check coverage by segment.

And no method reached 90%. March and April aren't exchangeable: April ran
slower, and CQR's misses show it, with 7.7% of trips longer than the top of the interval and 3.1% shorter than the
bottom. When I calibrated and tested on random halves of April itself, CQR covered 90.0%. The recipe keeps its
promise when its condition holds, and one month to the next it held only roughly. In production, recalibrate on
the most recent trips that have outcomes, and watch coverage as you would any other metric.

## Which one when

| Your situation | Start with | Then consider |
|---|---|---|
| You must explain each effect with an interval | OLS with robust or clustered errors | GLM, GAM |
| Few rows (hundreds), many columns | ridge or elastic net | PCA (compressing the columns) plus a linear model, Gaussian process |
| Tabular, thousands to millions of rows | gradient boosting | random forest as a check, stacking if a sliver matters |
| Skewed positive target | Gamma GLM, or log target with smearing | boosting with a Gamma or Tweedie objective |
| Counts | Poisson GLM | negative binomial, boosting with a Poisson objective |
| Must extrapolate a trend | linear model, or model the change | trees on the residuals of a trend |
| Text, images or audio as input | embeddings from a pre-trained network, then ridge or boosting | fine-tune the network |
| Repeated measures, nested groups | mixed-effects model | boosting with grouped cross-validation |
| Need a range or a promise | conformalised quantile regression | full distribution models |

### If the rows are a time series

Predicting next week's demand from its own past is forecasting. The tools here still apply, with four changes.
Compare with a seasonal naive forecast. Build features from the past only: lags, rolling means, calendar. Validate
with a rolling origin. And check that the residuals have no autocorrelation left. Exponential smoothing and ARIMA are strong on a few
series; one boosted model across all series often wins on thousands. Start with
[ML Atlas: Time Series Modeling](https://yaksh-patel.github.io/ml-guide/#timeseries).

## What goes to Part 9

Carry these into [Part 9]({{ '/blog/2026/12/28/ds-pipeline-09-tuning-final-model/' | relative_url }}), skipping Parts 7 and 8:

- **The model family and why**: LightGBM, within 0.03 minutes of the best, at about a quarter of CatBoost's cost.
- **The metric**: MAE in minutes, with RMSE and bias beside it.
- **The bar**: the route median, 5.31 on this track's 100,000-trip sample and 4.97 learned from the full training set, which is the figure Part 9 uses. Every later claim is measured against it.
- **The validation design**: earlier months train, a later month judges, differences resampled by day.
- **Known weak spots**: routes without history, long trips, a tendency to run low on April.
- **An open question**: absolute and squared error tied on April with the final settings.
- **The interval recipe**: CQR with a recent calibration month.
- **An unopened test set.**

## Mistakes I'd watch for

1. **Testing normality on the raw target or the features.** The assumption is about the errors, and it is often the least important one.
2. **Dropping features by VIF from a model that only predicts.** You lose signal to fix a problem you don't have.
3. **Reading a coefficient as "the effect of".** It is the difference between rows that share every other feature in the model. Add a feature and the meaning changes.
4. **Trusting default standard errors on grouped data.** Mine were seven times too small.
5. **Exponentiating a log prediction and summing it.** Totals came out 9% low here before the correction.
6. **Optimising MAPE.** You will ship a model that guesses low and scores well.
7. **Declaring a winner at the third decimal place** without an interval on the difference.
8. **Reporting only overall coverage** for an interval, or only an overall MAE for a model.

## Checklist

- The target's shape has been looked at, and the loss matches the question (mean, median or quantile).
- There is a baseline that uses the best simple rule, scored on the same rows.
- Residuals have been plotted against every important feature, the prediction, and time.
- If coefficients are reported: robust or clustered errors, VIFs, and a written note on what was left out.
- The most influential rows have been read by a person.
- Scaling, encoding and history features are fitted inside the pipeline, on training rows only.
- At least one linear and one boosted model were tried on identical splits.
- The validation scheme respects time and groups.
- One primary metric was chosen before looking at results, with bias reported next to it.
- Differences between finalists come with an interval from paired resampling.
- Errors are broken down by segments a user would recognise.
- Intervals have been checked for coverage, overall and by segment.
- The test set hasn't been touched.

## Go deeper

- [An Introduction to Statistical Learning](https://www.statlearning.com/): free book; the chapters on linear regression and regularisation are the best next read.
- [statsmodels: regression diagnostics](https://www.statsmodels.org/stable/diagnostic.html): the tests used here, and more that I left out.
- [scikit-learn: metrics and scoring](https://scikit-learn.org/stable/modules/model_evaluation.html): exact definitions, including which loss suits which target.
- [scikit-learn: Tweedie regression on insurance claims](https://scikit-learn.org/stable/auto_examples/linear_model/plot_tweedie_regression_insurance_claims.html): a full worked example of zero-heavy, skewed targets.
- [Making and Evaluating Point Forecasts](https://arxiv.org/abs/0912.0902): Gneiting's paper on why the metric must match the quantity you ask for.
- [Conformalized Quantile Regression](https://arxiv.org/abs/1905.03222) and [A Gentle Introduction to Conformal Prediction](https://arxiv.org/abs/2107.07511): the method behind the intervals, then the friendliest tutorial on it.
- [Forecasting: Principles and Practice](https://otexts.com/fpp3/): the free standard text if your rows are a time series.
- The scripts behind every number here are `parts/part06_*.py` in the [companion repository](https://github.com/Yaksh-Patel/ds-pipeline-nyc-taxi).
