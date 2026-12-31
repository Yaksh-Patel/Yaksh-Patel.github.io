---
title: "Part 4: EDA and preprocessing, with missing data done properly"
date: 2026-12-28
categories: [ml-systems]
tags: [data-science-pipeline, missing-data, imputation, data-leakage]
series: ds-pipeline
part: 4
series_child: true
read_time: 38
math: true
excerpt: "Split first, look second, then fill gaps, tame outliers, scale and encode, with real measurements of what each choice does to linear and tree models."
---

[Part 3]({{ '/blog/2026/12/28/ds-pipeline-03-raw-data/' | relative_url }}) ended with a clean training
table: one row per NYC yellow taxi trip, 100,000 sampled trips a month, with the plainly impossible rows removed. This
part turns that table into something a model can learn from. You come in with trustworthy rows. You
leave with a split you won't regret, a page of notes on how the data behaves, and a preprocessing
object that treats training data and tomorrow's data in exactly the same way. The longest stretch is on
missing values, because that is where linear and logistic models are easiest to hurt.

<aside class="in-short" aria-label="In short" markdown="1">

**In short** (April 2024, the validation month; MAE in minutes)

- A random split promised 3.80. The real next month gave 4.13. [Split before you look](#split-before-you-look)
- Adding the fare, which isn't known at pickup, cut the error from 4.05 to 2.06. That is leakage, not skill. [Leakage, measured](#leakage-measured)
- How you fill a gap moved a linear model by up to 1.0 minute and a tree model by 0.2 at most. [A fair test of the imputers](#a-fair-test-of-the-imputers)
- Median filling cut a coefficient by 40%. [What filling does to a coefficient](#what-filling-does-to-a-coefficient)
- Multiple imputation covered the truth 94% of the time on simulated trips and 34% on real ones, until a helper column brought it to 92%. [Checking the intervals](#checking-the-intervals)
- LightGBM's own handling of categories scored 4.62. The next best encoding scored 5.97. [Categories](#categories)

</aside>

<details class="toc" markdown="1">
<summary>On this page</summary>

* toc
{:toc}

</details>

## Split before you look

EDA (exploratory data analysis) means looking at the data before modelling it. Preprocessing means
reshaping it so that a model can use it. Both come *after* the split, because every chart you look at
and every average you compute is a way for information to reach your decisions.

You need three sets:

- **Training**: everything is learned here, including medians, scales and category codes.
- **Validation**: where you compare ideas. You will look at it many times, so its score slowly becomes
  optimistic.
- **Test**: opened once, at the end, for the number you report.

The rule for choosing how to split: **make the held-out data differ from the training data in the same
way that future data will.** Our model will predict trips in months it has never seen, so I split by
month: train on January to March 2024, validate on April, test on May.

```python
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import train_test_split

from taxi.data import SEED, splits
from taxi.model import make_pipeline   # LightGBM on pickup-time columns

train, valid, test = splits()          # Jan-Mar, Apr, May 2024
y = "duration_min"

fit, held = train_test_split(train, test_size=0.2, random_state=SEED)
model = make_pipeline().fit(fit, fit[y])
for name, d in {"random 20%": held, "April": valid, "May": test}.items():
    print(name, round(mean_absolute_error(d[y], model.predict(d)), 2))
```

The measure is MAE, mean absolute error: how many minutes the prediction is off by, on average.

| Same model, scored on | MAE (minutes) | Median trip there (minutes) |
|---|---|---|
| a random 20% of January to March | 3.80 | 12.2 |
| April | 4.13 | 13.0 |
| May | 4.67 | 13.5 |

A random split would have promised 3.80 minutes. (April reads 4.13 here and 4.10 in other parts
only because this model was fitted on four fifths of the training rows.) Part of the gap is that spring trips are longer, so
there is more to get wrong. That is the point: the future is allowed to be harder, and a random split
hides it.

The May row breaks the rule I gave three paragraphs ago, so here is its status. It is printed once, to
show that the error keeps growing as the data moves further from training. It chose nothing: no column,
filling, encoding or setting in this series is picked by looking at May. Every comparison from here to
[Part 9]({{ '/blog/2026/12/28/ds-pipeline-09-tuning-final-model/' | relative_url }}) is scored on April,
and everything in this part that is *learned* (medians, scales, category averages, the EDA notes) comes
from January to March.

### Which split when

| Your data | Split | Why |
|---|---|---|
| Rows are independent and nothing drifts | Random | Simple, and it is honest here |
| Rare class, or a small dataset | Stratified (same class share in each part) | A random draw can leave too few positives |
| Several rows per customer, patient or device | Grouped (a customer is on one side only) | Otherwise the model recognises the person |
| Predictions are about the future | By time | Tests what you will actually do |
| Both groups and time | By time, then check new and returning groups separately | They are usually different problems |

### Cross-validation variants

Cross-validation repeats the split several times and averages the scores. That gives a steadier number
and a sense of its spread.

| Variant | Use it when |
|---|---|
| `KFold` | Independent rows; 5 or 10 folds |
| `StratifiedKFold` | Classification, especially with a rare class |
| `GroupKFold`, `StratifiedGroupKFold` | Repeated rows per person, shop, image or document |
| `TimeSeriesSplit` | Ordered data: each fold trains on the past and scores the next block |
| Repeated k-fold | Small data, where one round is too noisy |
| Leave-one-out | Tiny data only; slow, and the score can be very variable |

With time-ordered data, leave a gap between training and validation when the target takes time to
become known, or when lagged features reach across the border. More in
[ML Atlas: Cross-Validation](https://yaksh-patel.github.io/ml-guide/#crossval).

## Leakage, measured

**Leakage** means the model was trained or scored with information it will not have when it is used.
Scores go up, and the live model disappoints.

| Type | Example here | The guard |
|---|---|---|
| Target leakage | Using the metered distance or fare, which exist only at drop-off | Ask of every column: is it known at the moment of prediction? |
| Preprocessing leakage | Computing medians, scales or category averages on all months | Fit on training rows only, inside a pipeline |
| Time leakage | A random split, or a route average that includes later trips | Split by time; build history from the past |
| Group leakage | The same patient in training and test | Grouped split |
| Duplicate leakage | The same record on both sides of the split | Remove duplicates before splitting |

Our prediction moment is pickup. To see what one careless column does, I trained the same LightGBM
model four times and scored April each time.

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds04-split.html %}</div>
  <figcaption>Two lines that must not be crossed: between months, and inside each trip. The bars are measured on April.</figcaption>
</figure>

| Columns the model was given | April MAE, minutes |
|---|---:|
| Honest: only what is known at pickup | 4.05 |
| Honest + tip | 3.65 |
| Honest + metered distance | 3.32 |
| Honest + fare | 2.06 |

Honest columns give 4.05 minutes. You will see 4.10 for "LightGBM with default settings" in other
parts. Both are the same model on the same columns and the same rows. The shared pipeline passes the
zone and borough codes to LightGBM as plain integers; for this test I declared them as categories, which the [Categories](#categories) section below shows is the better
treatment, and that is worth 0.05 minutes. The comparison that matters here is between rows of the
same experiment.

Adding the fare gives 2.06, because a taxi meter partly charges
for time: the fare *is* the answer, slightly blurred. The tip surprised me more. It looks harmless, yet
it cuts the error to 3.65, because people tip a share of the fare. Leakage travels through anything
computed from the answer.

A good way to catch it is to look at which columns the model leans on. With the fare included, it took
81% of the model's total gain (gain is how much a column's splits reduced the error). When one column
dominates like that, or a score improves far more than you expected, treat it as a bug report.

How much harm preprocessing leakage does varies. A mean computed on 400,000 rows instead of 300,000
barely moves. Anything that uses the *target*, such as category averages or feature selection, can do
serious damage, and so can anything on small data. The habit costs nothing, so I don't try to guess
which case I'm in.

## EDA in order

EDA is a list of questions, asked in an order where each answer helps the next. Use training rows only.

1. **Shape and grain.** How many rows, and what is one row? Here: 300,000 rows, one per trip.
2. **Types.** Run `train.dtypes` and read it. Which numbers are really labels? `PULocationID` 237 is
   not bigger than 230 in any useful sense; it is a zone code. Which whole numbers arrived as decimals?
   `passenger_count` is a float here only because a column with gaps can't be a plain integer in
   pandas. Are the dates real dates, or text?
3. **The target**, alone.
4. **Each column**, alone: range, common values, gaps.
5. **Each column against the target.**
6. **Time**: does anything change from month to month?
7. **Segments**: do important groups behave differently?

```python
import numpy as np

t = train[y]
print(t.describe(percentiles=[.5, .95, .99]).round(1))
print("skew", round(t.skew(), 2), "skew of log", round(np.log(t).skew(), 2))

people = train["passenger_count"]
print(people.value_counts(dropna=False, normalize=True).round(3))
print(train.groupby("hour")[y].median().round(1))
print(train.groupby("pu_borough")[y].agg(["median", "size"]))
print(train.groupby("month_id")[y].median().round(1))
print("correlation with hour", round(train["hour"].corr(t), 3))
```

### What it showed, and what I wrote down

**The target has a long right tail.** The median trip is 12.1 minutes and the mean is 15.5; 1% of trips
last over 63 minutes. Skew, a measure of lopsidedness where 0 is symmetric, is 2.47. After taking logs
it is −0.05. A few long trips will dominate any squared-error loss, so a log scale is worth trying.

**Hour matters, and correlation can't see it.** The correlation between hour and duration is 0.002. The
hourly medians still run from 10.0 minutes at 6am to 13.3 at 2pm. Pearson correlation, the usual kind,
measures straight lines, and this relationship goes up and comes back down. Spearman correlation, which
works on ranks and so catches any steadily rising or falling curve, does no better here (0.011) for
the same reason. Plot it, always. A correlation table is still worth a glance for a different purpose:
finding input columns that nearly copy each other, which
[Part 6]({{ '/blog/2026/12/28/ds-pipeline-06-regression/' | relative_url }}) tests properly.

**The data drifts, even inside three months.** The median trip is 11.7 minutes in January, 12.1 in
February and 12.6 in March. That is the first sign that a later month will be harder than an earlier
one, and it is why the split is by time.

**Segments differ a lot.** 90% of trips start in Manhattan, with a median of 11 minutes. Those from
Queens, where both big airports are, have a median of 32. A single average error would hide how the
model does there.

**Some values are gaps in disguise.** 3,330 trips report zero passengers, and all but one come from the
same vendor. A taxi with nobody in it doesn't produce a trip, so that zero almost certainly means
"not entered". The
[official data dictionary](https://www.nyc.gov/assets/tlc/downloads/pdf/data_dictionary_trip_records_yellow.pdf)
also lists rate code 99 as "null/unknown". Look for these stand-ins in every dataset: 0, −1, 99, 999,
1 January 1900, "N/A", an empty string.

**Duplicates.** There are no exact copies, and one pair agrees on time, route and duration. Decide what
makes a row unique before you count. Then find out *why* copies exist: a double load should be removed,
while two honest identical events should stay.

I keep these notes as a table with three columns: what I saw, what it might mean, what I'll do about
it. A chart without a decision attached is decoration.

### Automated tools

A profiling report covers steps 1 to 4 in one line and is a good first look.
[fg-data-profiling](https://pypi.org/project/fg-data-profiling/) is the current name of what used to be
ydata-profiling, and pandas-profiling before that;
[Sweetviz](https://github.com/fbdesignpro/sweetviz) compares two datasets side by side. I haven't run
either here. Run them on a sample, and don't let them replace the questions: no tool knows that a taxi
can't carry zero people.

## Why values go missing

Start here, before choosing any method. The reason for the gap decides which methods are safe. There
are three standard cases.

| Name | Meaning | Example |
|---|---|---|
| **MCAR**, missing completely at random | The gap has nothing to do with any value, seen or unseen | A sensor drops 1 reading in 100 by chance |
| **MAR**, missing at random | The gap depends only on things you *can* see | Older app versions don't send the field, and you know the version |
| **MNAR**, missing not at random | The gap depends on the hidden value itself, even after using everything you can see | People with very high incomes skip the income question |

"Missing at random" is a badly chosen name: MAR data can be very lopsided. It only promises that the
columns you have explain the lopsidedness. Put precisely: among rows that look the same on everything
you observed, the gap must not depend on the value that is hidden.

You can find evidence against MCAR by checking whether the gaps relate to other columns. You **cannot**
tell MAR from MNAR using the data alone, because the evidence you'd need is the part that is missing.
That judgement comes from knowing how the data was collected.

### The passenger count, investigated

`passenger_count` is empty in 6.7% of the training table, meaning the 300,000 cleaned and sampled
trips from January to March. The first check is where, and together with what:

```python
gap = train["passenger_count"].isna()
print(gap.groupby(train["month_id"]).mean().round(3))
print(gap.groupby(train["pu_borough"]).mean().round(3))
for c in ["RatecodeID", "congestion_surcharge", "airport_fee"]:
    print(c, (train[c].isna() == gap).all())            # True, True, True
print("payment_type 0:", ((train["payment_type"] == 0) == gap).all())   # True
```

- Four columns are missing on exactly the same rows.
- Those rows are exactly the ones with `payment_type` 0, which the data dictionary calls a "Flex Fare
  trip".
- The share is 3% at 10am and 23% at 4am; 7% for Manhattan pickups and 35% for Brooklyn ones.
- These trips are longer: a median of 14.7 minutes against 11.9.
- It grows. In the training table it is 4.1% in January, 5.2% in February and 10.8% in March.
- The full raw files, before cleaning, give 4.7% in January, 6.2% in February, 11.9% in March, and
  15.5% by January 2025, the way
  [Part 3]({{ '/blog/2026/12/28/ds-pipeline-03-raw-data/' | relative_url }}) counts them. The raw shares are a little higher in every month because the cleaning rules remove
  these trips slightly more often than others. Both counts describe the same thing; quote the one
  that matches the rows you are talking about. (The 2025 figure is a count of blanks in a raw file
  and decides nothing here. That month is otherwise kept for
  [Part 13]({{ '/blog/2026/12/28/ds-pipeline-13-monitoring/' | relative_url }}).)

So this is not chance, which rules out MCAR. It is **structurally missing**: one kind of trip arrives
without these fields. In the three-name scheme it sits nearest to MAR, because a column we can see (the
trip type) explains the gap completely. Whether those trips also carry unusual numbers of passengers is
the part no check can answer. The gap is a fact about the trip, and a growing one. That gives three decisions. Keep a flag that says
"this was missing". Watch its share every month. And confirm that the flag is knowable at pickup, since
a field that is only blank in the final record would be leakage too.

One more trap sits here. Four columns with identical gaps produce four identical flags. In a linear
model without a penalty, identical columns make the coefficients impossible to separate, so keep one.

## Ways to fill a gap

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds04-missing-path.html %}</div>
  <figcaption>My order of questions. Only the last two are about technique.</figcaption>
</figure>

| Method | Good for | What goes wrong |
|---|---|---|
| **Delete rows**: drops any row with a gap | Few gaps, and rows you will never have to predict | Loses data; can skew the sample; no answer for a live row with a gap |
| **Delete the column**: drops the feature | Mostly empty and no signal in the gap | Throws away the flag as well |
| **Mean or median**: one number for everyone | A quick, sturdy default for numbers | Shrinks the spread and weakens links to other columns |
| **Mode**: the most common value | Categories with very few gaps | Inflates the biggest group; a "missing" level is usually better |
| **Constant**: 0, −1 or "missing" | When the gap has a meaning, or for trees | In a linear model without a flag, 0 is read as a real zero |
| **Group-wise**: the median of similar rows | A clear grouping, such as route type or region | Small groups are noisy; needs a fallback for new groups |
| **kNN**: averages the most similar rows that have the value | Small data, curved relationships | Slow; needs scaling; must keep the training rows to use it |
| **Iterative (MICE style)**: predicts each column from the others, in rounds | Several related columns with gaps | More to break; too tidy if you need p-values |
| **Multiple imputation**: several plausible tables, then pooled | Coefficients, intervals, p-values | More work; needs a sensible imputation model |
| **Forward fill**: repeats the last known value | Sensors, prices, slow-changing states | Stale values after a long gap |
| **Flag**: adds a 0/1 "was missing" column | Alongside nearly any of the above | Stops working if the reason for gaps changes |
| **Leave it**: the model handles it | Gradient-boosted trees | Linear, SVM, kNN and most neural nets can't |

Two notes on using them.

**Mean or median?** With skewed columns the median is safer, since a few giant values can't drag it.
For symmetric columns it hardly matters.

**Time series.** Fill forwards, never backwards: `bfill` and two-sided interpolation both use the
future. Set a limit, fill within each series, and add a column for how old the value is.

```python
import pandas as pd

readings = pd.DataFrame({
    "sensor": ["a"] * 5 + ["b"] * 2,
    "temp": [20.0, None, None, None, 23.0, None, 18.0],
})
readings["filled"] = readings.groupby("sensor")["temp"].ffill(limit=2)
print(readings)   # a: 20, 20, 20, NaN, 23    b: NaN, 18
```

Sensor b's first reading stays empty: there was no past to copy, and sensor a's last value is not its
business.

## What each model family needs

| Model family | Gaps allowed? | Needs scaling? |
|---|---|---|
| Linear regression | No | Only for reading coefficients |
| Ridge, lasso, logistic regression | No | Yes |
| SVM, kNN, k-means | No | Yes, essential |
| Neural networks | No | Yes |
| Random forest | Depends on the library | No |
| Gradient boosting (LightGBM, XGBoost, CatBoost) | Yes | No |

The same families again, for the two other things this part prepares:

| Model family | Skew and outliers in the inputs | Categories |
|---|---|---|
| Linear regression | Hurt a lot | One-hot or target encoding |
| Ridge, lasso, logistic regression | Hurt | One-hot or target encoding |
| SVM, kNN, k-means | Hurt distances | One-hot, with care |
| Neural networks | Slow or upset training | Embeddings or one-hot |
| Random forest | Little effect | Depends on the library |
| Gradient boosting | Little effect | Often built in |

A tree only asks "is this value above 3.2?", so it cares about order and not size. Everything that
multiplies, adds or measures distance cares about size.

scikit-learn's own trees and random forests accept gaps too; its
[imputation guide](https://scikit-learn.org/stable/modules/impute.html) lists every estimator that does.
In boosting, each split learns which side the missing rows should go to, so "missing" becomes one more
answer to the question.

There is a trap in that. If a column had **no** gaps in training, the model never learned a side for
them. I tested LightGBM with such a column: a missing value got exactly the same prediction as the
value 0, even though 0 was far outside the training range. Nothing warned me. Validate inputs before
they reach the model.

### Linear and logistic regression in detail

Give either of them a gap and scikit-learn stops with `Input X contains NaN`. That error is a favour.
Here is what these models need, in the order I'd do it:

1. **No gaps, with the reason recorded.** Fill the value and add a flag. The flag has its own
   coefficient, which says how much rows with a gap differ from what the filled value suggests.
2. **A filling that respects the other columns.** A linear model shares credit between related columns.
   Fill one of them crudely and its coefficient shrinks while its neighbours take the credit. The next
   section measures it.
3. **Roughly straight relationships.** Linear regression adds up straight-line effects on the target;
   logistic regression does so on the log-odds, $$\ln\frac{p}{1-p}$$. Use logs, splines or bins for
   curves.
4. **Extreme inputs dealt with.** One far-away point can tilt the whole line.
5. **Comparable scales**, if there is a penalty. `LogisticRegression` in scikit-learn applies one by
   default.
6. **Categories as numbers that mean something.** With one-hot columns, an intercept and no penalty,
   drop one level: otherwise the columns always add up to 1 and copy the intercept.
7. **No near-copies among the columns** if you plan to read the coefficients. This is
   multicollinearity, tested in [Part 6]({{ '/blog/2026/12/28/ds-pipeline-06-regression/' | relative_url }})
   for regression and [Part 7]({{ '/blog/2026/12/28/ds-pipeline-07-classification/' | relative_url }})
   for classification.

Normally distributed *inputs* are not on the list. Neither model assumes that.

## A fair test of the imputers

The real gap makes a poor test, because passenger count hardly affects trip time. I filled it three
ways and also removed it. The linear model's April MAE stayed between 4.89 and 4.90, and the tree's
between 4.18 and 4.21. That is a useful result in itself: check that a column matters before you spend
a day imputing it.

For a proper test I used a strong column where I know the truth: the route's usual distance in miles.
It has no gaps of its own, so I made them. I hid 30% of it, in training and in April, in three ways,
one per mechanism:

- **MCAR**: a coin flip.
- **MAR**: more often for drop-off zones where trips usually run long, which is a column the model sees.
- **MNAR**: more often when the distance itself is long.

So the trips and the durations below are real, and the gaps are manufactured. That is the only way to
know which mechanism you are looking at and what the hidden values were.

Then I filled the gap and trained three models: linear regression, LightGBM, and a logistic regression
for a simple yes/no question, "will this trip take over 20 minutes?". (The series' real classification
target, `is_late`, barely depends on route length, so it can't show the difference.) Each figure is an
average over three repeats of 12,000 training and 12,000 April trips.

In both tables the best filling in each column is in bold. "Nothing hidden" is the reference, so it doesn't compete.

**Linear regression, April MAE in minutes** (lower is better)

| Filling | MCAR | MAR | MNAR |
|---|---|---|---|
| Nothing hidden | 5.81 | 5.81 | 5.81 |
| Zero | 6.60 | 6.49 | 6.88 |
| Median | 6.49 | 6.36 | 6.70 |
| Median + flag | 6.47 | 6.31 | 6.16 |
| Zero + flag | 6.47 | 6.31 | 6.16 |
| Group median + flag | 6.18 | 5.98 | **5.84** |
| kNN | **6.08** | **5.93** | 6.16 |
| Iterative + flag | 6.16 | 6.16 | 5.96 |
| Delete rows in training, median when predicting | 6.51 | 6.82 | 7.43 |
| Column dropped | 6.93 | 6.93 | 6.93 |

**LightGBM, April MAE in minutes**

| Filling | MCAR | MAR | MNAR |
|---|---|---|---|
| Nothing hidden | 4.52 | 4.52 | 4.52 |
| Left missing | 5.06 | **4.96** | **4.91** |
| Zero | 5.06 | 4.99 | 4.93 |
| Median | 5.07 | 4.98 | 4.92 |
| Group median + flag | **5.03** | **4.96** | **4.91** |
| kNN | 5.08 | 5.01 | 5.11 |
| Iterative, no flag | 5.10 | 5.02 | 5.04 |
| Delete rows in training, median when predicting | 5.52 | 5.58 | 7.10 |

What I take from it:

**The linear model cares a great deal; the tree barely does.** Leave row deletion aside for a moment.
Between the worst and best filling the linear model moves by 0.5 minutes under MCAR and by 1.0 under
MNAR (6.88 down to 5.84). The tree moves by 0.2 at most (5.11 down to 4.91 under MNAR). Differences of a
few hundredths are noise.

**With a flag, the filled value stops mattering to a plain linear model.** Zero + flag and median + flag
give the same error to every decimal I checked. The flag's coefficient absorbs whatever constant you
chose. That is exact for unpenalised linear regression, and only approximate once there is a penalty.

**The flag earns its place when the gap carries information.** Under MCAR it is worth 0.02 minutes.
Under MNAR it is worth 0.53, because "missing" now quietly means "long route".

**Clever imputers help the linear model, and can hurt the tree.** Without a flag, the iterative fill was
worse than leaving gaps alone in every one of my nine runs, by 0.08 minutes on average. It replaces an
honest "unknown" with a confident guess, and the tree can't tell the two apart.

**Deleting rows is a poor choice for prediction.** It was the worst filling as soon as the gaps had a
pattern. The model learns on short routes, then meets live rows that have gaps and still need an answer.

The logistic model tells the same story. I score it with log loss, which punishes confident wrong
probabilities (lower is better). With nothing hidden it is 0.365. Under MNAR it is 0.449 with zero,
0.433 with the median, 0.390 with median + flag, 0.376 with group median + flag, and 0.720 after
deleting rows.

### What filling does to a coefficient

Prediction is half the story. With nothing hidden, the linear model says each extra mile on the route
adds 2.05 minutes, holding the other columns fixed. After hiding 30% purely by chance:

| Filling (MCAR) | Minutes per mile |
|---|---|
| Nothing hidden | 2.05 |
| Zero | 0.97 |
| Median | 1.21 |
| Median + flag | 1.29 |
| Group median | 1.87 |
| Iterative | 2.00 |
| Delete rows | 2.00 |

The gaps were pure chance, and median filling still cut the coefficient by 40%. Filled rows all claim
the same distance, so the model explains their differences with the other columns, such as whether the
trip is in Manhattan. Those columns take credit that belongs to distance. If someone will read your
coefficients, median filling is not a neutral choice.

The last two rows match for a reason. The iterative imputer guesses distance as a straight-line mix of
the other columns, so those rows hold nothing new *about distance*. The slope comes from the complete
rows alone. What you gain is keeping everything else in those rows.

### When the reason for the gaps changes

The flag learned under MNAR that missing means long. Suppose a system change later makes gaps random. I
scored the MNAR-trained linear models on April with 30% random gaps:

**Linear regression, April MAE in minutes**

| Filling | Gaps as in training | Gaps become random |
|---|---|---|
| Median | 6.70 | 6.68 |
| Median + flag | 6.16 | 6.93 |
| Group median + flag | 5.84 | 6.61 |
| Iterative, no flag | 6.32 | 6.33 |

The flag's advantage turned into a loss. Flags are worth using, and they make the missing share
something to monitor. [Part 13]({{ '/blog/2026/12/28/ds-pipeline-13-monitoring/' | relative_url }})
picks that up. In our data the share more than tripled in a year.

### The code

`IterativeImputer` became a stable part of scikit-learn in version 1.10, the one used here
([release notes](https://scikit-learn.org/stable/whats_new/v1.10.html)). Older versions need
`from sklearn.experimental import enable_iterative_imputer` first.

```python
from sklearn.impute import IterativeImputer, KNNImputer, SimpleImputer
from sklearn.pipeline import make_pipeline as sk_pipeline
from sklearn.preprocessing import StandardScaler

median_flag = SimpleImputer(strategy="median", add_indicator=True)
knn = sk_pipeline(StandardScaler(), KNNImputer(n_neighbors=10))  # scale first
iterative = IterativeImputer(random_state=SEED, add_indicator=True)

cols = ["passenger_count", "hour", "is_weekend"]
median_flag.fit(train[cols])                  # training rows only
filled = median_flag.transform(valid[cols])   # April gets Jan-Mar medians
print(median_flag.statistics_, filled.shape)  # one extra column: the flag
```

Two defaults to know. `add_indicator=True` only makes a flag for columns that had gaps during `fit`. And
a column that is completely empty in training is silently dropped unless you set
`keep_empty_features=True`.

Speed matters too. On 12,000 + 12,000 rows, kNN took about 2 seconds and the iterative imputer under
0.1. kNN compares every row with every training row, so its cost climbs quickly as the data grows.

## Multiple imputation, for when you need to be sure

**Optional: for when someone will read the coefficients.** If you only need predictions, skip to
[which filling to use when](#which-one-when) or to [Outliers](#outliers).

Everything so far fills each gap once and then forgets that it was a guess. For prediction that is
usually fine. If you want to *explain*, with a coefficient, an interval or a p-value, it isn't: the
software counts invented values as if they were observed, and reports too much certainty.

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds04-filled.html %}</div>
  <figcaption>140 real trips, with long trips losing their distance more often. Each way of filling leaves its own fingerprint on the correlation, r.</figcaption>
</figure>

The mean flattens the relationship. The best guess exaggerates it. A random draw around the best guess
gets the shape right, but a single draw still pretends we know which draw was real.

**Multiple imputation** fixes that by admitting the guess:

1. Make $$m$$ filled tables. Each uses a different random draw, and slightly different settings for the
   imputation model, since those are uncertain too.
2. Fit your model on each table.
3. Pool the $$m$$ answers with **Rubin's rules**.

The pooled estimate is the average, $$\bar{q} = \frac{1}{m}\sum_{j=1}^{m} \hat{q}_j$$. Its variance has
two parts:

$$
T = \bar{U} + \left(1 + \frac{1}{m}\right) B
$$

$$\bar{U}$$ is the average squared standard error, the usual uncertainty from having a finite sample.
$$B$$ is the variance *between* the $$m$$ estimates, which is the uncertainty that comes from not
knowing the missing values. The extra $$B/m$$ is the price of using a finite number of tables. Filling
once leaves you with no $$B$$ at all, and no way to notice. The interval is then
$$\bar{q} \pm t_{\nu}\sqrt{T}$$, with degrees of freedom $$\nu$$ that shrink as the gaps account for
more of the doubt; the code uses the Barnard-Rubin formula for them.

```python
from scipy import stats

def slope(x, y):
    """OLS slope, its variance (HC3: allows unequal scatter), residual df."""
    Z = np.column_stack([x, np.ones(len(x))])
    inv = np.linalg.inv(Z.T @ Z)
    b = inv @ Z.T @ y
    e = (y - Z @ b) / (1 - np.einsum("ij,jk,ik->i", Z, inv, Z))
    return b[0], (inv @ ((Z * (e**2)[:, None]).T @ Z) @ inv)[0, 0], len(y) - 2

def rubin(est, var, df_full):
    m, q = len(est), np.mean(est)
    within, between = np.mean(var), np.var(est, ddof=1)
    total = within + (1 + 1 / m) * between
    lam = (1 + 1 / m) * between / total   # share of doubt from the gaps
    old = (m - 1) / lam**2
    obs = (df_full + 1) / (df_full + 3) * df_full * (1 - lam)
    return q, total, old * obs / (old + obs)   # Barnard-Rubin df

d = train[train["trip_distance"] >= 0.2].sample(500, random_state=1)
x = np.log(d["trip_distance"].to_numpy())
minutes = np.log(d["duration_min"].to_numpy())
rng = np.random.default_rng(1)
gappy = np.where(rng.random(500) < 0.4, np.nan, x)

fits = []
for i in range(20):                                # m = 20 filled tables
    imp = IterativeImputer(sample_posterior=True, max_iter=2, random_state=i)
    done = imp.fit_transform(np.column_stack([gappy, minutes]))  # with outcome
    fits.append(slope(done[:, 0], minutes))
q, var, df = rubin([f[0] for f in fits], [f[1] for f in fits], fits[0][2])
half = stats.t.ppf(0.975, df) * np.sqrt(var)
print(f"slope {q:.3f}, 95% interval {q - half:.3f} to {q + half:.3f}")
```

### Checking the intervals

The question: by what percentage does trip time rise when distance rises by 1%? This is an explanation,
so metered distance is allowed. On all the training trips of at least 0.2 miles the answer is 0.65.

I ran the check twice, and the two must not be confused. The first run uses **simulated** trips: 500
at a time, drawn from a tidy bell-curve model with the same averages, spreads and slope as the taxi
data. The second uses **real** trips, 500 at a time from the training table. In both I hid about 40% of
the distances, more often for trips that took long. Trip time is never hidden, so the gap depends only
on something observed: this is MAR, the case multiple imputation is designed for. A 95% interval should
contain the truth 95% of the time.

First the simulated trips, 500 repeats:

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds04-coverage.html %}</div>
  <figcaption>The first 25 repeats on simulated trips. A method can fail by aiming at the wrong place, or by being too sure.</figcaption>
</figure>

| Simulated trips | Average slope | Intervals with the truth |
|---|---|---|
| Nothing missing | 0.649 | 96% |
| Complete rows only | 0.621 | 78% |
| Mean | 0.621 | 89% |
| Best guess, once | 0.731 | 1% |
| Random draw, once | 0.651 | 88% |
| Multiple, m = 20 | 0.649 | 94% |

The second table shows where the bad intervals come from. The middle column is how much the estimate
really varied across the 500 repeats. The last is the standard error the method reported, on average.
When the claim is smaller than the reality, the intervals are too short.

| Simulated trips | Real spread | Claimed standard error |
|---|---|---|
| Nothing missing | 0.018 | 0.018 |
| Complete rows only | 0.025 | 0.025 |
| Mean | 0.025 | 0.030 |
| Best guess, once | 0.022 | 0.018 |
| Random draw, once | 0.022 | 0.018 |
| Multiple, m = 20 | 0.021 | 0.019 |

Complete rows and the mean aim at the wrong value, 0.621. The single best guess aims further off and
claims the precision of a full dataset, so almost none of its intervals reach the truth. A single
random draw aims correctly and is still too sure. Pooling 20 draws is the only filling that is both on
target and close to honest about its width.

Then the real trips, 300 repeats, and it broke:

| Multiple imputation, m = 20 | Average slope | Intervals with the truth |
|---|---|---|
| Simulated trips | 0.649 | 94% |
| Real trips | 0.707 | 34% |
| Real trips, plus a helper column | 0.656 | 92% |

On real trips multiple imputation gave 0.707, and only 34% of its intervals contained the truth of
0.65. The imputation model assumed that distance follows a straight line in trip time with even
scatter. The simulated trips obey that by construction, and real trips don't. What repaired it was a
better helper column: adding the route's usual distance to the *imputation* model, though not to the
final regression, brought the slope to 0.656 and coverage to 92%.

So multiple imputation is as good as the model doing the guessing. To give it a fair chance:

- Include every variable from the final analysis, **including the outcome**. Leaving the outcome out
  weakens the relationship you are trying to measure.
- Add helper columns that predict the missing value or the gap.
- Compare the filled values with the observed ones, on a plot.
- Use enough tables. Stef van Buuren's
  [free book](https://stefvanbuuren.name/fimd/sec-howmany.html) notes that 3 to 5 was the classic
  advice, and that 20 to 100 is often better.
- It assumes MAR. If you suspect MNAR, shift the filled values up and down by plausible amounts and
  report whether your conclusion survives. That is a sensitivity analysis.

Including the outcome is right for explanation and **wrong for prediction**. A live row has no outcome,
so an imputer that relies on it can't run, and in evaluation it leaks the answer.

The loop above is written out by hand so that every step is visible. Two libraries package it. In
Python, statsmodels has [`MICE`](https://www.statsmodels.org/stable/imputation.html), which does the
drawing and the pooling. In R, the [`mice`](https://cran.r-project.org/package=mice) package is the
standard, and it is the one van Buuren's book is written around. I haven't run either of them here;
what I say about them follows their documentation, and every number in this section comes from the
scikit-learn loop.

### When dropping rows is fine

Deletion has a bad name, and mostly earns it for prediction. For *coefficients* it is better than its
reputation. If the chance of a gap doesn't depend on the outcome (once the predictors are accounted
for), and the model is right, complete rows give unbiased regression coefficients, even when the gap
depends on the missing value itself. For logistic regression there is a further case. If only one
variable has gaps, and they depend on the outcome but not on the predictors, every coefficient except
the intercept is still fine. Van Buuren
[sets out the conditions](https://stefvanbuuren.name/fimd/sec-when.html). In my test, long *trips* lost
their distance: the gap depended on the outcome in a linear regression, which is the case that fails.

### Which one when

| Situation | What I'd use |
|---|---|
| Boosted trees, prediction | Leave the gap |
| Linear or logistic, prediction, first version | Median + one flag |
| Linear or logistic, prediction, important column | Group median or iterative, + flag; compare on validation |
| Reading coefficients or p-values | Multiple imputation, or complete rows if the gap ignores the outcome |
| The gap means "none" | Fill with that meaning, + flag |
| Categories | "missing" as its own level |
| Over about half empty | Test the flag alone against the filled column |
| Time series | Forward fill with a limit, + age of the value |
| Missing *target* | Drop those rows from training, and ask why the label is missing |

## Outliers

An outlier is a value far from the rest. It can be an error, a rare truth, or the very thing you're
looking for. Detection is arithmetic, and the decision is yours.

I ran the common detectors on 100,000 **raw** January trips, before cleaning. In that sample the longest
trip lasts 1,439 minutes, 50 trips last over 20 hours, and 1.2% fall outside 1 to 180 minutes, the range
I consider believable.

| Detector and its rule | Flagged | Of those, unbelievable |
|---|---|---|
| **z-score**: more than 3 standard deviations from the mean | 0.09% | 77% |
| **IQR**: more than 1.5 × IQR outside the quartiles | 5.7% | 1.2% |
| **MAD**: robust z above 3.5 | 4.5% | 1.5% |
| **IQR on the log**: the same rule after taking logs | 1.9% | 63% |
| **Isolation Forest**: told to flag 1%, using time, miles and fare | 1.0% | 7% |

The IQR (interquartile range) is the distance between the 25th and 75th percentiles. MAD is the median
distance from the median; the robust z is $$0.6745\,(x - \text{median}) / \text{MAD}$$. An Isolation
Forest is a set of random trees that finds rows which are easy to separate from the rest.

- **The z-score is loosened by the outliers it is looking for.** Day-long trips inflate the standard
  deviation, so its upper limit is 119 minutes. Its lower limit is below zero, so a trip of ten seconds
  always passes. It caught 6% of the unbelievable rows.
- **The IQR rule flags ordinary airport trips.** Its upper limit is 36 minutes. Two thirds of what it
  flags starts or ends in an airport zone, against 10% of all trips. Delete those and the model never
  learns airports.
- **On the log scale it does far better.** It assumes a roughly symmetric shape, so give it one. It caught
  every unbelievable trip, including those under a minute. (A duration of zero or less has no log; I
  counted those as flagged.)
- **An Isolation Forest finds unusual, not wrong.** Again, 63% of its picks were airport trips.
  [Part 8]({{ '/blog/2026/12/28/ds-pipeline-08-unsupervised/' | relative_url }}) covers finding odd rows
  as a goal of its own.

The best detector was a sentence of domain knowledge: a taxi trip lasts between 1 and 180 minutes.

Some errors look perfectly ordinary, and no detector on duration alone will find them. On 10 March 2024
the clocks jumped from 2am to 3am. The files store local time, so a trip that crossed that moment seems
to last an hour longer than it did. [Part 3]({{ '/blog/2026/12/28/ds-pipeline-03-raw-data/' | relative_url }})
found 978 of them among the 1am to 2am pickups, with a median of 76 minutes. The same kind of trip a week
earlier had a median of 14. They pass the 1 to 180 rule, so they stay in the training data. They are too few to matter to our averages, but the fix,
had we needed one, is to correct the hour and keep the row.

The reverse happens too: a value that looks like nonsense can have an explanation. Negative fares are
mostly refunds, though not only, and Part 3 takes them apart. Ask what produced a value before you
delete it. Then decide:

| Decision | When |
|---|---|
| Correct | You know what went wrong and can undo it, as with the clock change |
| Remove | It is impossible, and you can state the rule in words |
| Treat as missing | The row is fine but one value is impossible |
| Cap (winsorise) | Real but extreme, and the model is linear or distance-based; learn the caps on training rows |
| Transform | The whole column is skewed |
| Use a robust model or loss | Extremes are real and frequent; absolute error or Huber loss |
| Keep | Trees, or when the extremes are the point: fraud, faults |

Be careful with the **target**. Removing hard cases from validation or test data improves the score and
nothing else. Whatever rule you apply must also be possible in production, where you can't throw away a
passenger because the trip looks odd.

## Scaling

Scaling puts columns on comparable ranges. All of these are learned from training rows.

| Scaler | Use it when |
|---|---|
| **Standard**: subtract the mean, divide by the standard deviation | The default for linear, SVM, PCA, neural nets |
| **Min-max**: subtract the minimum, divide by the range (max − min) | You need a fixed range, as with pixels; one extreme squashes the rest |
| **Robust**: subtract the median, divide by the IQR | Outliers you've decided to keep |

To see who notices, I gave five models the same five columns, with route distance in feet, so that one
column has values in the thousands. The figures are April MAE in minutes, from 30,000 training trips. "Std" is the standard scaler,
"Linear" is plain linear regression, and lasso and ridge keep the same penalty strength (`alpha=1`) in
every column:

| Model | Raw | Std | Min-max | Robust |
|---|---|---|---|---|
| kNN | 5.10 | 4.67 | 4.73 | 4.68 |
| Lasso | 5.90 | 6.00 | 8.95 | 5.96 |
| Ridge | 5.91 | 5.91 | 5.91 | 5.91 |
| Linear | 5.91 | 5.91 | 5.91 | 5.91 |
| LightGBM | 4.44 | 4.44 | 4.43 | 4.44 |

kNN needs it, because the column in feet was drowning out the others. Plain linear regression gives the
same predictions whatever the units; only the coefficients are rescaled. Ridge didn't care, because this
penalty is tiny next to 30,000 rows. Lasso is the instructive one. The same penalty means something
different on each scale, and min-max made it far too strong. So scale first, *then* tune the penalty.

For logistic regression the cost shows up as time: its solver took 222 steps on raw columns and 9 on
standardised ones. If you see a convergence warning, check the scaling before raising
`max_iter`.

## Skewed columns

A log or power transform pulls in a long tail. It matters for models that draw straight lines.

- **Log** needs values above 0. `log1p`, the log of $$1 + x$$, accepts zeros.
- **Box-Cox** learns the best power, $$(x^\lambda - 1)/\lambda$$, from positive data. $$\lambda = 0$$ is
  the log.
- **Yeo-Johnson** does the same and also accepts zeros and negatives.

Trip distance has a skew of 3.34. After `log1p` it is 1.20, after a plain log 0.54, after Yeo-Johnson
0.14, and after Box-Cox −0.03. The least skewed version did not win, though. With the route's usual
distance as the column, linear regression's April MAE went from 5.91 raw to 5.45 with `log1p`, and only
to 5.62 with Yeo-Johnson. What helps is a straighter relationship with the target, and a symmetric
histogram doesn't guarantee one. LightGBM moved by 0.02 or less either way.

Transforming the *target* is a separate decision with its own trap when converting predictions back.
[Part 6]({{ '/blog/2026/12/28/ds-pipeline-06-regression/' | relative_url }}) covers it.

## Categories

Models need numbers, and a zone code is a name. The number of distinct values, the **cardinality**,
drives the choice. We have 236 pickup zones and 257 drop-off zones in training.

| Encoding | Good for | Watch for |
|---|---|---|
| **One-hot**: a 0/1 column per level | Linear models, few levels | Many columns; group the rare levels |
| **Ordinal**: 1, 2, 3… | Truly ordered levels; trees | Invents an order for a linear model |
| **Target (mean)**: the level's average target | Many levels, linear models | Leaks unless cross-fitted |
| **Frequency**: how common the level is | A cheap extra column | Two levels with equal counts look the same |
| **Hashing**: levels mapped into a fixed number of columns | Huge or endless sets of levels | Collisions; hard to explain |
| **Embeddings**: a learned short vector per level | Neural nets, plenty of data | Needs data for each level |
| **Native**: the library groups levels itself | LightGBM, CatBoost, XGBoost | Can overfit rare levels |

With only the two zones plus hour, weekend and night flags, April MAE in minutes was:

| Encoding | Columns | Ridge | LightGBM |
|---|---|---|---|
| Zone number as it is | 2 | 8.81 | 6.08 |
| Frequency | 2 | 8.58 | 5.97 |
| Hashing | 64 | 8.24 | 6.85 |
| One-hot, rare levels grouped | 159 | 7.02 | 5.98 |
| Target, cross-fitted | 2 | 7.08 | 6.20 |
| Native | 2 | | 4.62 |

For the linear model, one-hot and target encoding lead, and target encoding does it with 2 columns
instead of 159. For LightGBM, native handling wins easily, since one split can send any group of zones
left and the rest right.

### Target encoding without fooling yourself

Replace each category with its average target and you've put the answer into the input. For a route seen
once, the "average" *is* that trip's duration. I encoded pickup and drop-off as a single route: 4,526
routes in 30,000 trips, 40% of them seen once.

| LightGBM on the encoded route | Training MAE (min) | April MAE (min) |
|---|---|---|
| Naive averages | 3.51 | 5.30 |
| Cross-fitted | 4.74 | 5.13 |

The naive version looks superb in training and falls apart in April. **Cross-fitting** computes each
row's value from the *other* folds, so no row sees its own answer. Rare levels are also pulled towards
the overall average, which is called smoothing. In fairness, a plain linear model on this single column
did slightly better with the naive version in April (5.30 against 5.40), so the gain isn't automatic.
The honest training score is.

```python
from sklearn.preprocessing import TargetEncoder

zones = ["PULocationID", "DOLocationID"]
enc = TargetEncoder(target_type="continuous", random_state=SEED)
tr_enc = enc.fit_transform(train[zones], train[y])   # cross-fitted
va_enc = enc.transform(valid[zones])                 # full training averages
```

In [scikit-learn's version](https://scikit-learn.org/stable/modules/generated/sklearn.preprocessing.TargetEncoder.html),
`fit_transform(X, y)` and `fit(X, y).transform(X)` give **different** results on training data, on
purpose. Only the first is cross-fitted. Inside a pipeline you get the right one.

**New levels will appear.** April has three pickup zones that the training sample never saw. Decide now:
`handle_unknown="ignore"` for one-hot, a spare code for ordinal, the overall average for target encoding.

Dates and hours need care as well, since 23:00 and 00:00 are neighbours.
[Part 5]({{ '/blog/2026/12/28/ds-pipeline-05-features/' | relative_url }}) turns them into features.

## Class imbalance, text and images

**Class imbalance.** If one class is rare, split with stratification, or check its share in each time
block, and leave the balance alone for now. Never resample before splitting: copies of the same row land
on both sides. [Part 7]({{ '/blog/2026/12/28/ds-pipeline-07-classification/' | relative_url }}) measures
what helps.

**Text.** Fix the encoding, remove markup and exact or near duplicates, and decide what to do with
personal details. For counts and TF-IDF (word counts weighted by rarity), lower-casing and trimming rare
words help. For transformer models, do very little and use the tokeniser the model was trained with.
Treat empty text as a level of its own.

**Images.** Check for corrupt files, wrong rotation and mixed colour modes. Resize, then normalise with
the *pretrained model's* means and deviations if you use one. Random flips and crops (augmentation) go
on training images only, and only when they keep the label true: a flipped "b" is a "d". Split by patient
or by scene, not by image.

**Small data.** Prefer simple fillings, few encoded columns and repeated cross-validation. Every number
you learn in preprocessing is one more thing to overfit.

## One container for all of it

Each step above learns something from training data: a median, a scale, a set of averages. Keep them as
loose variables and one day you'll refit a scaler on the test set, or forget a step in production. A
scikit-learn `Pipeline` runs the steps in order, and a `ColumnTransformer` sends each group of columns
to its own steps. `fit` learns everything, and `predict` only applies it.

```python
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import Ridge
from sklearn.model_selection import TimeSeriesSplit, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder

from taxi.features import ZonePairHistory   # each route's usual time and miles

def zero_to_missing(X):
    """A taxi with 0 passengers is an unfilled form, so treat it as a gap."""
    return X.replace(0, np.nan)

prep = ColumnTransformer([
    ("skewed", sk_pipeline(FunctionTransformer(np.log1p), StandardScaler()),
     ["pair_median_min", "pair_median_miles"]),
    ("people", sk_pipeline(FunctionTransformer(zero_to_missing),
                           SimpleImputer(strategy="median",
                                         add_indicator=True),
                           StandardScaler()),
     ["passenger_count"]),
    ("zones", sk_pipeline(TargetEncoder(target_type="continuous",
                                        random_state=SEED),
                          StandardScaler()), zones),
    ("few levels", OneHotEncoder(handle_unknown="ignore"),
     ["VendorID", "pu_borough", "do_borough", "hour", "dow"]),
])
linear = Pipeline([("history", ZonePairHistory()), ("prep", prep),
                   ("model", Ridge())])

linear.fit(train, train[y])
print(mean_absolute_error(valid[y], linear.predict(valid)))   # 4.93

in_time = train.sort_values("pickup_at")
scores = cross_val_score(linear, in_time, in_time[y], cv=TimeSeriesSplit(4),
                         scoring="neg_mean_absolute_error")
print(-scores)   # 4.76 4.71 4.84 4.88
```

Every fold refits the medians, the averages and the scales on its own past, so the cross-validation
scores are honest. Columns that you don't list, such as the fare, are dropped by default, which is a
useful safety net.

The April result deserves a plain reading: 4.93 minutes, when simply quoting the route's usual time
gives 4.97. All this care produced a *sound* linear model, and its preprocessing was never going to
supply what it lacks. Better features come next, and better-suited models after that. The final model of
this series reaches 3.90 on the same month.

Two practical notes. Define helper functions like `zero_to_missing` in a module and not in a notebook,
because a saved pipeline stores only their name; [Part 10]({{ '/blog/2026/12/28/ds-pipeline-10-packaging/' | relative_url }})
shows how that breaks. And keep one container per model family: the tree version of this needs neither
scaling nor imputation.

## Mistakes I'd watch for

1. **Filling gaps before splitting.** The medians then know about April. The same goes for scaling, encoding
   and choosing features.
2. **Using a random split out of habit** when the model will predict the future.
3. **Trusting an impressive jump.** Adding the tip improved our error by 10%, and it doesn't exist yet at
   pickup.
4. **Filling with 0 without a flag in a linear model.** It cut our distance coefficient by more than half.
5. **Reading p-values from a table that was filled once.** The intervals are too narrow, and may be in the
   wrong place.
6. **Putting the target in an imputer for a predictive model.** That is correct for explanation, and leakage
   here.
7. **Deleting whatever the IQR rule flags.** On skewed data, that removes your most valuable customers, or
   your airport trips.
8. **Missing the disguised gaps.** `isna()` reports nothing for 0 passengers or rate code 99.

## Checklist

- The split matches how the model will be used, and it was made before any charts.
- Duplicates were checked before splitting, with a written definition of "duplicate".
- Every column has an answer to "is this known at prediction time?".
- The test set has chosen nothing: no column, filling or setting was picked by looking at it.
- EDA notes list what was seen, what it might mean and what was decided.
- Stand-in values (0, −1, 99, "N/A") have been turned into real gaps.
- For each column with gaps, the likely reason is written down.
- Columns that go missing together share one flag.
- The imputer was chosen for the model family and the purpose: prediction or explanation.
- Every outlier rule can be said in words and applied in production.
- Columns are scaled for any model with distances, penalties or gradient steps.
- Target encoding is cross-fitted, and new categories have a defined path.
- Every learned number lives inside one pipeline, fitted on training rows.
- The missing share per column is recorded, ready for monitoring.

## Go deeper

- [Flexible Imputation of Missing Data](https://stefvanbuuren.name/fimd/) by Stef van Buuren: the best
  single source on missing data, free online.
- [scikit-learn: Common pitfalls](https://scikit-learn.org/stable/common_pitfalls.html): leakage and
  inconsistent preprocessing, with short examples.
- [scikit-learn: Comparing scalers on data with outliers](https://scikit-learn.org/stable/auto_examples/preprocessing/plot_all_scaling.html):
  what each scaler does, in pictures.
- [On the consistency of supervised learning with missing values](https://arxiv.org/abs/1902.06931): why
  simple constant filling can be fine for prediction even though it is poor for inference.
- [Leakage and the reproducibility crisis in ML-based science](https://reproducible.cs.princeton.edu/): a
  survey of published results undone by leakage, in 30 fields.
- [ML Atlas: Feature Engineering](https://yaksh-patel.github.io/ml-guide/#featureeng) and
  [ML Atlas: Linear & Logistic Regression](https://yaksh-patel.github.io/ml-guide/#linlog): my own study
  notes on both sides of this part.
- The [companion repository](https://github.com/Yaksh-Patel/ds-pipeline-nyc-taxi) has the full scripts
  behind every number here, in `parts/part04_*.py`.
