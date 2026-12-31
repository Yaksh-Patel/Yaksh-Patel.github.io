---
title: "Part 5: Feature engineering and selection"
date: 2026-12-28
categories: [ml-systems]
tags: [data-science-pipeline, feature-engineering, feature-selection, leakage]
series: ds-pipeline
part: 5
series_child: true
read_time: 34
math: true
excerpt: "Building features that hold up in production, then choosing between them, with ten planted noise columns to show which selection methods can be fooled."
---

You have a clean table, split by time, and you know its gaps and oddities. This part turns it into
a set of **features**: the input columns a model learns from, each one computable at prediction
time, each one having earned its place.

This is the last shared part. After it the series splits into regression, classification and
unsupervised, and you pick one.

The running example is New York yellow taxi trips. Coming in are rows of trips with the columns
that exist at pickup, and the job is to predict `duration_min` at the moment the passenger gets in.

The model trains on January to March 2024, validates on April and tests on May. Errors are
**MAE**, mean absolute error: how many minutes off the prediction is, on average.

Every model score in this part is measured on April, the validation month. Choosing features is a
decision, and a decision made by looking at the test month uses the test month up. May stays
closed for decisions until [Part 9]({{ '/blog/2026/12/28/ds-pipeline-09-tuning-final-model/' | relative_url }}).

<aside class="in-short" aria-label="In short" markdown="1">

**In short** (April 2024, the validation month; MAE in minutes)

- Route history took the error from 5.56 to 4.10. No other group of features came close. [What makes a good feature](#what-makes-a-good-feature)
- I planted ten columns of pure noise. Split counts, gain and SHAP kept all ten. [Ten planted noise columns](#ten-planted-noise-columns)
- Those ten columns cost only 0.04 minutes at 30,000 rows. [Ten planted noise columns](#ten-planted-noise-columns)
- Four features give 86% of all the improvement there is. [How many to keep](#how-many-to-keep-the-elbow)
- Choosing features outside cross-validation got an AUC of 0.89 out of pure noise. Done properly it was 0.51. [Selecting outside cross-validation](#selecting-outside-cross-validation)

</aside>

<details class="toc" markdown="1">
<summary>On this page</summary>

* toc
{:toc}

</details>

## What makes a good feature

Feature engineering is turning what you know about the problem into columns. The model can
only learn from what is in the row in front of it. If it matters that this route is usually
slow, or that traffic is bad right now, some column has to say so.

I ask four questions of every candidate:

1. **Does it exist at prediction time?** The metered distance is an excellent predictor of
   trip duration and is unknown until the trip ends.
2. **Would it have this value at prediction time?** This is the harder one. "Average pace
   between 5 and 6 pm" exists as a column in your table, but at 5:10 pm nobody knows it yet.
3. **Is there a reason it should work?** A one-sentence mechanism is enough. Features with no
   story are the ones that stop working without warning.
4. **Can production compute it the same way?** A feature needing a two-hour batch job can't
   serve a request that must answer in 50 milliseconds.

Failing question 1 or 2 is **leakage**: information from the future, or from the answer,
getting into the inputs. [Part 4]({{ '/blog/2026/12/28/ds-pipeline-04-eda-preprocessing/' | relative_url }})
shows how good a leaky score can look. Most leaks are born here, in feature engineering,
because every aggregate is a chance to include a row it shouldn't.

Here is what each group of features was worth on the taxi data. Every row is the same
default LightGBM model (gradient-boosted decision trees, trained on absolute error), so
only the columns change.

| Features given to the model | Columns | April MAE (min) |
|---|---:|---:|
| Zones, boroughs, vendor, passenger count | 6 | 5.85 |
| + calendar (hour, day, weekend, night) | 10 | 5.56 |
| + route history | 14 | 4.10 |
| + zone geometry | 20 | 3.89 |
| + pace of traffic in the last hour | 21 | 3.80 |

<aside class="in-short" id="used-from-here-on" aria-label="Used from here on" markdown="1">

**Used from here on:** the 14-column set, 4.10 with default settings. **Not used:** zone geometry and last-hour pace.

The rest of the series does not use the last two rows. Parts 6 to 13 all work with the 14-column
set, and the final model in Part 9 is trained on it. That is a choice about the series, and
the table gives no support for it on accuracy: both additions help. I fixed one small feature
set early so that every part trains, packages, deploys and monitors the same model, built from
the trip records alone.

The pace feature has a practical obstacle as well: at serving time it
needs a live feed of finished trips, which this project doesn't have. The geometry columns have
no such obstacle, since they come from one static file, and on a real project I would add them.

</aside>

The raw columns already contain the zones, so in principle the model could work out each
route's typical duration itself. In practice, 300,000 trips spread over 11,158 distinct routes
is too thin for that, and handing it the answer as a column is worth 1.5 minutes. For
comparison, tuning the 14-column model's settings with 25 trials
([Part 9]({{ '/blog/2026/12/28/ds-pipeline-09-tuning-final-model/' | relative_url }})) took
validation from 4.10 to 3.90. Six geometry columns did the same with no tuning at all.

Set up, using the shared code from the companion project:

```python
import numpy as np
import pandas as pd
from taxi.data import RAW, SEED, splits
from taxi.features import CAT, NUM, ZonePairHistory

tr, va, _ = splits()                       # Jan-Mar and Apr 2024; May is not used here
hist = ZonePairHistory().fit(tr)           # explained below
trh, vah = hist.transform(tr), hist.transform(va)
```

## Features from a single row

These need nothing but the row itself: its numbers, its timestamp, its categories, its place on
a map, its text.

### Numbers: ratios, bins, curves, crosses

Which numeric features are worth building depends on what the model can't do for itself. A
**linear model** draws straight lines and adds them up, so every curve and every "it depends"
has to be supplied. A **tree model** cuts columns at thresholds, so it finds curves and many
interactions on its own, and gains nothing from rescaling. It is poor at ratios, though: a
diagonal boundary between two columns takes many small steps to imitate.

**Ratios and differences** are the first thing I try. Price per square metre, spend this month
over spend last month, clicks over impressions. Dividing by the thing that makes rows
comparable is often most of the modelling a problem needs. Watch the denominator: decide what
happens at zero, and remember that 1 click in 2 views is a much shakier 50% than 500 in 1,000.

**Bins** cut a number into ranges. They are easy to explain and handle odd shapes, at the
price of throwing away everything inside a bin and jumping at each edge. **Polynomials** add
$$x^2$$ and $$x^3$$: smooth, but the ends swing wildly just outside the data. **Splines** are
low-degree curves joined smoothly at points called knots, and they are my default when a linear
model needs a curve.

To compare them fairly I gave a linear regression one input, the route's usual distance, in
four forms. RMSE (root mean squared error, which punishes big misses more) is the right
yardstick here because it is what linear regression minimises.

| One input, four shapes | April RMSE (min) |
|---|---:|
| Straight line | 9.14 |
| 10 equal-count bins | 9.20 |
| Degree-3 polynomial | 8.86 |
| Cubic spline, 6 knots | 8.74 |

Binning came out worse than a plain line. The top bin starts at 7.4 miles, so an 8-mile route
and a 20-mile one get the same prediction. Binning a number "to make it cleaner" usually
deletes information.

An **interaction** is a feature whose effect depends on another one. Rush hour adds more
minutes to a long route than to a short one, so hour and route length interact. The usual way
to say that is to multiply them.

```python
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, PolynomialFeatures, StandardScaler

base = ColumnTransformer([("h", OneHotEncoder(), ["hour", "is_weekend"]),
                          ("x", StandardScaler(), ["pair_median_min"])])
additive = make_pipeline(base, Ridge(1.0))
crossed = make_pipeline(
    base, PolynomialFeatures(2, interaction_only=True, include_bias=False), Ridge(1.0))

for m in (additive, crossed):
    m.fit(trh, trh["duration_min"])
    print(mean_absolute_error(vah["duration_min"], m.predict(vah)))
# 4.76, then 4.56
```

The crossed version improves validation MAE from 4.76 to 4.56, and grows from 27 columns to 378.
That growth is the catch. All terms up to degree 2 of 50 columns make 1,325 features; up
to degree 3, 23,425. Cross the pairs you have a reason for, and add a penalty (ridge or lasso,
which shrink weights towards zero) if you cross more than a handful.

### Dates and times: the clock is a circle

A timestamp is several features in one: hour, day of week, month, weekend, public holiday,
days since the last event, days until payday. Pull out the ones with a mechanism.

The hour has a trap. As a number, 23 and 0 are as far apart as hours can be, but they are
neighbours on the clock. The usual repair is **cyclical encoding**: put the hour on a circle and
use its two coordinates.

$$
h_{\sin} = \sin\left(\frac{2\pi h}{24}\right), \qquad h_{\cos} = \cos\left(\frac{2\pi h}{24}\right)
$$

You need both. The sine alone gives 2 am and 10 am the same value.

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds05-clock.html %}</div>
  <figcaption>The same 24 hours as a ruler and as a circle, and what each one lets a linear model learn from the real trips.</figcaption>
</figure>

Does it matter? It depends on the model. I gave a linear regression the route's usual minutes
plus the hour in five forms, all scored on validation:

| Hour given to a linear regression as | Columns | April MAE (min) |
|---|---:|---:|
| Nothing | 0 | 4.99 |
| A number, 0 to 23 | 1 | 4.99 |
| One sin/cos pair | 2 | 4.78 |
| Periodic spline | 8 | 4.77 |
| One-hot, a column per hour | 24 | 4.76 |

The raw number was worth nothing: average delay goes down, up and down again over a day, and
the best straight line through that is almost flat. The sin/cos pair fixes most of it with two
columns. One-hot (a 0/1 column for each hour) does slightly better because a single wave can't
bend sharply enough for 5 am.

LightGBM didn't care: 4.098 with the raw hour, 4.094 with sin/cos. A tree can cut the day
wherever it likes. So use cyclical encoding for linear models, neural networks, k-nearest
neighbours, k-means and anything else that uses distances or weighted sums. For trees, leave
the plain integer.

```python
def add_clock(d):
    a = 2 * np.pi * d["hour"] / 24
    return d.assign(hour_sin=np.sin(a), hour_cos=np.cos(a))
```

Two reminders for dates. Convert to local time before taking the hour, or a daylight saving
change will shift your rush hour. And be careful with features that only ever increase, such as
the year or a row number: a tree can't extrapolate past the largest value it was trained on.

### Categories: say what you know

[Part 4]({{ '/blog/2026/12/28/ds-pipeline-04-eda-preprocessing/' | relative_url }}) covers encodings
(one-hot, ordinal, target, hashing). Here the question is a different one: what do I *know*
about this category that the model doesn't?

`PULocationID = 132` is only a label. That it is JFK airport, sits in Queens, has a 39-minute
median trip and sends over half its passengers to Manhattan is knowledge, and each of those facts
can be a column. Three moves cover most cases:

- **Roll up.** Zone to borough, product to department, postcode to region. Rare levels borrow
  strength from their parent.
- **Describe.** Replace or accompany the label with properties of the thing: size, age, type,
  position on a map.
- **Summarise history.** What usually happens with this level. It gets its own section
  below, and on this data it was by far the largest gain.

Decide too what happens to a level never seen in training. Sooner or later production will
send you one.

### Places on a map

The trip records give zone numbers and no coordinates, but the city publishes the zone shapes
(`taxi_zones.zip`, on the [trip records page](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page)).
The companion project's `python -m taxi.download`, the same command that fetches the trip files,
puts it at `data/raw/taxi_zones/taxi_zones.zip`. Leave it zipped: DuckDB's
[spatial extension](https://duckdb.org/docs/stable/core_extensions/spatial/overview) reads the
zipped shapes directly. From the centre of each zone I made six columns: straight-line miles
between the two centres, the compass bearing, and both sets of coordinates.

```python
import duckdb

con = duckdb.connect()
con.sql("INSTALL spatial; LOAD spatial")     # downloads the extension the first time
zones = con.sql(f"""
    SELECT LocationID, avg(ST_X(c)) AS x, avg(ST_Y(c)) AS y      -- feet, New York state plane
    FROM (SELECT LocationID, ST_Centroid(geom) AS c
          FROM ST_Read('/vsizip/{RAW}/taxi_zones/taxi_zones.zip/taxi_zones/taxi_zones.shp'))
    GROUP BY LocationID""").df().astype({"LocationID": "int64"}).set_index("LocationID")

def add_geo(d):
    pu, do = (zones.reindex(d[c]).to_numpy() for c in ("PULocationID", "DOLocationID"))
    dx, dy = ((do - pu) / 5280).T            # feet to miles
    return d.assign(geo_miles=np.hypot(dx, dy), geo_bearing=np.degrees(np.arctan2(dx, dy)) % 360,
                    pu_x=pu[:, 0], pu_y=pu[:, 1], do_x=do[:, 0], do_y=do[:, 1])

trg, vag = add_geo(trh), add_geo(vah)
```

The rank correlation between `geo_miles` and the distance on the meter is 0.91, and it needs no
trip history, so it works for a route nobody has taken before. Geometry covers
the gaps that history leaves.

If you have latitude and longitude, don't use Pythagoras on degrees, because a degree of longitude
shrinks as you move away from the equator. Use the **haversine** formula, the distance over a sphere:

```python
def haversine_miles(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = (np.sin((lat2 - lat1) / 2) ** 2
         + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2)
    return 2 * 3958.8 * np.arcsin(np.sqrt(a))          # 3958.8: Earth's mean radius in miles

haversine_miles(40.7580, -73.9855, 40.6413, -73.7781)  # Times Square to JFK: 13.5
```

Other location features worth knowing: distance to the nearest station or competitor, counts within a
radius, and grid cells such as geohash or H3, which turn a point into a category you can aggregate
by.

### Text and images

**Text.** Start with **TF-IDF** (term frequency times inverse document frequency): one column per word
or phrase, weighted up when it is frequent in this document and down when it is frequent everywhere.

```python
from sklearn.feature_extraction.text import TfidfVectorizer

names = pd.read_csv(RAW / "taxi_zone_lookup.csv")["Zone"].dropna()
M = TfidfVectorizer(ngram_range=(1, 2)).fit_transform(names)   # one row per zone name
print(M.shape, M.nnz / np.prod(M.shape))
```

The zone names, a few hundred short phrases, already make 610 mostly-zero columns. Linear models handle that
well and distance-based ones don't. TF-IDF knows "East Harlem North" is like "East Harlem South" because they
share words. It has no idea that a cab and a taxi are the same thing.

**Embeddings** do: a
pre-trained neural network turns each text into a few hundred numbers, placed so that similar meanings sit close
together. [Sentence Transformers](https://sbert.net/) is a good open-source starting point. Try
TF-IDF first, because it is quick, cheap and explainable. Then see whether embeddings beat it by enough to
justify running a second model in production. Pin the embedding model's version: change it and every
feature changes. [ML Atlas: Tokenization & Embeddings](https://yaksh-patel.github.io/ml-guide/#tokenization)
goes deeper.

**Images and audio** follow the same pattern. Take the numbers a pre-trained network produces just before
its output layer and use them as columns beside your tabular ones.

## History features, and the row that sees itself

An **aggregate** (or history) feature summarises past rows that share something with this one:
this customer's average order, this machine's failures in 90 days, this route's usual
duration. The companion project has one such transformer, `ZonePairHistory`. This is its `fit`:

```python
def fit(self, X, y=None):
    g = X.groupby(["PULocationID", "DOLocationID"]).agg(
        pair_median_min=("duration_min", "median"),
        pair_median_miles=("trip_distance", "median"),
        n=("duration_min", "size"),
    )
    self.pair_ = g[g["n"] >= self.min_trips].drop(columns="n")
    self.pu_ = X.groupby("PULocationID").agg(
        pu_median_min=("duration_min", "median"), _pu_miles=("trip_distance", "median"))
    self.do_ = X.groupby("DOLocationID").agg(do_median_min=("duration_min", "median"))
    self.min_, self.miles_ = X["duration_min"].median(), X["trip_distance"].median()
    return self
```

Line by line:

- **The `groupby`** builds one row per route, a pickup zone and drop-off zone pair. The median is
  used because a single three-hour trip would drag a mean.
- **`trip_distance` appears, legally.** This trip's metered distance is unknown at pickup.
  The usual distance of earlier trips on the same route is known. The aggregate turns a forbidden
  column into an allowed one.
- **`min_trips`, 5 by default,** drops routes with too little history. A median of two trips is
  mostly noise.
- **`pu_` and `do_`** are zone-level summaries. In `transform`, a route with no entry falls back to
  the pickup zone's median, and an unknown zone to the overall median. In April, 4.7% of trips
  needed a fallback.
- **It is a scikit-learn transformer,** with `fit` and `transform`. So it can live inside a
  `Pipeline`, learn from training rows only, and travel with the model to production
  ([Part 10]({{ '/blog/2026/12/28/ds-pipeline-10-packaging/' | relative_url }})).

There is a subtle flaw, and you will meet it in every history feature. When a training trip is
transformed, its own duration is part of the median it receives. On a route with thousands of trips
that is harmless. On a route with one trip, the "usual duration" *is* that trip's duration: the
answer, copied into the inputs. And 4,574 of the 11,158 routes appear exactly once in training.

The repair is **out-of-fold** features. Split the training rows into folds, and give each fold
the history learned from the others, so that no row sees itself:

```python
from sklearn.model_selection import KFold

def out_of_fold(d, min_trips, k=5):
    parts = []
    for fit_ix, use_ix in KFold(k, shuffle=True, random_state=SEED).split(d):
        parts.append(ZonePairHistory(min_trips).fit(d.iloc[fit_ix]).transform(d.iloc[use_ix]))
    return pd.concat(parts).sort_index()

train_features = out_of_fold(tr, min_trips=1)                  # for fitting the model
valid_features = ZonePairHistory(min_trips=1).fit(tr).transform(va)   # all of training
```

I measured both, with and without the five-trip minimum. "Feature alone" is the error of simply
predicting the route's median.

Each cell is MAE on the training rows, then on validation.

| History built from | Feature alone | Model |
|---|---:|---:|
| Any route, in-sample | 3.86&nbsp;→&nbsp;4.80 | 3.37&nbsp;→&nbsp;4.14 |
| Any route, out-of-fold | 4.40&nbsp;→&nbsp;4.80 | 3.66&nbsp;→&nbsp;**4.01** |
| 5+ trips, in-sample | 4.39&nbsp;→&nbsp;4.97 | 3.65&nbsp;→&nbsp;4.10 |
| 5+ trips, out-of-fold | 4.58&nbsp;→&nbsp;4.97 | 3.74&nbsp;→&nbsp;4.09 |

Read the first row. In training the feature looks accurate to 3.86 minutes; on new data it is
off by 4.80. The model learned to trust it accordingly, and paid for it. Building the feature out of
fold makes its training quality closer to its real quality, and validation error drops from
4.14 to 4.01. Part of the remaining gap is time, since trips in April ran longer than in winter.

Be clear about what that 0.13 compares. The first row is the worst arrangement of the four, and it
is not what the shared class does. The shared class is the third row, and against it the gain is
0.09. Each row is also a single training run, so a difference of 0.01 means nothing.

The five-trip minimum is another answer to the same problem. It drops the routes where one row is
a large share of its own median, and that removes nearly all of the damage: with the minimum in
place, going out of fold changes the model from 4.10 to 4.09, which is no change. What the minimum
costs is the knowledge in thin routes. The feature alone is 4.97 on validation with it and 4.80
without. Out-of-fold history lets you keep those routes safely. The shared class takes the minimum
because it is simpler. If I were chasing accuracy I would use the second row.

The same idea has other names. As an encoding it is cross-fitted target encoding, which
[Part 4]({{ '/blog/2026/12/28/ds-pipeline-04-eda-preprocessing/' | relative_url }}) measures. scikit-learn's
[`TargetEncoder`](https://scikit-learn.org/stable/modules/generated/sklearn.preprocessing.TargetEncoder.html)
does it for you in `fit_transform`, which is why its docs warn that `fit(X, y).transform(X)`
gives a different answer. CatBoost has its own ordered version. Where rows have a
clear time order, the strictest form is **expanding** history: each row uses only rows that
finished before it. [ML Atlas: Feature Engineering](https://yaksh-patel.github.io/ml-guide/#featureeng)
works through smoothing, the other half of target encoding.

## Windows and point-in-time joins

Route history is a slow-moving fact. Traffic is a fast-moving one, and no column in the table
describes it. So I built one: **minutes per mile across every taxi trip that finished in the last
hour**, from the raw files. Across January to May it runs from about 2.5 on a clear road to 6.3
in heavy traffic (5th to 95th percentile).

The word that matters is *finished*. A trip picked up at 5:20 that is still on the road at 5:40 has
no duration yet, although its pickup is in the past.

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds05-window.html %}</div>
  <figcaption>Filter on when a fact became known, never on when the event began. The trip still on the road is the one people get wrong.</figcaption>
</figure>

Joining each row to the latest value known at that moment is a **point-in-time join**, also
called an as-of join. [Part 3]({{ '/blog/2026/12/28/ds-pipeline-03-raw-data/' | relative_url }})
introduced it on daily route averages; here it works at the scale of minutes. The pattern has two steps: store every value with the time it became
known, then join backwards on that time.

```python
files = [f"{RAW}/yellow_tripdata_2024-{m:02d}.parquet" for m in range(1, 6)]
blocks = con.sql(f"""
    SELECT time_bucket(INTERVAL 15 minutes, tpep_dropoff_datetime) AS block,  -- not pickup
           sum(date_diff('second', tpep_pickup_datetime, tpep_dropoff_datetime) / 60.0) AS minutes,
           sum(trip_distance) AS miles
    FROM read_parquet({files}, union_by_name = true)
    WHERE tpep_dropoff_datetime BETWEEN '2024-01-01' AND '2024-06-01'
      AND trip_distance > 0 AND trip_distance < 100 AND fare_amount > 0 AND total_amount > 0
      AND date_diff('second', tpep_pickup_datetime, tpep_dropoff_datetime) BETWEEN 60 AND 10800
    GROUP BY 1 ORDER BY 1""").df().set_index("block").asfreq("15min")

last4 = blocks.rolling(4, min_periods=4).sum()
pace = pd.DataFrame({"pace_last_hour": last4["minutes"] / last4["miles"]})
pace["known_at"] = (pace.index + pd.Timedelta("15min")).astype(trh["pickup_at"].dtype)
pace = pace.dropna().reset_index(drop=True)

def add_pace(d):
    left = d[["pickup_at"]].reset_index().sort_values("pickup_at")
    j = pd.merge_asof(left, pace, left_on="pickup_at", right_on="known_at", direction="backward")
    return d.assign(pace_last_hour=j.set_index("index")["pace_last_hour"])

trp, vap = add_pace(trg), add_pace(vag)
```

A 15-minute block is complete only when it ends, so `known_at` is the *end* of the block. Using
the start would leak up to 15 minutes of future, and nothing would look wrong.

The feature took validation MAE from 3.89 to 3.80. I then broke it on purpose, sliding the window an
hour into the future, and validation MAE became 3.76. That is the uncomfortable part. A leak doesn't
always announce itself with a perfect score. This one looks like a slightly better idea, and you would
catch it only by asking what was known when.

There is one more honest limit. The city publishes these records as monthly files, after the
fact. Offline I can compute the last hour's pace; live, I would need a feed of finished trips. A
feature isn't real until something can supply it at prediction time, and that is the main reason
the pace is left out of the model the later parts ship. Allow for the delay as well: if
your feed runs ten minutes behind, add ten minutes to `known_at`.

### Lags and rolling windows

To forecast a series with an ordinary model, turn its past into columns: **lags**
(the value 1 hour, 24 hours, a week ago) and **rolling** statistics (mean, spread, maximum over the
last few hours). I counted all pickups in the city per hour and predicted the next hour with a linear
regression, trained on January to March and scored on April, where the average hour has 4,881 pickups.

```python
s = con.sql(f"""
    SELECT date_trunc('hour', tpep_pickup_datetime) AS t, count(*) AS trips
    FROM read_parquet({files}, union_by_name = true)
    WHERE tpep_pickup_datetime >= '2024-01-01' AND tpep_pickup_datetime < '2024-05-01'
    GROUP BY 1 ORDER BY 1""").df().set_index("t")["trips"].asfreq("h").fillna(0)

f = pd.DataFrame({"y": s} | {f"lag_{k}": s.shift(k) for k in (1, 2, 24, 168)})
f["mean_3h"] = s.shift(1).rolling(3).mean()     # shift first, then roll
f["mean_3h_leaky"] = s.rolling(3).mean()        # WRONG: includes the hour being predicted
```

| Predicting hourly pickups, April | MAE (pickups) |
|---|---:|
| Same hour last week, no model | 516 |
| Lags 1, 2, 24 and 168 hours | 379 |
| Those lags + shifted 3-hour mean | 379 |
| Those lags + *unshifted* 3-hour mean | 0.000 |

The unshifted mean contains the answer, and with two lags beside it, plain algebra gets it back
exactly. One missing `.shift(1)` did that. In this case the shifted mean added nothing to the lags,
which is also useful to know. If you forecast a day ahead, the shortest usable lag is 24 hours. See
[ML Atlas: Time Series Modeling](https://yaksh-patel.github.io/ml-guide/#timeseries).

## Automated feature engineering

Tools exist that generate features by the hundred, and it pays to know what each is good at.

| Tool | What it does | Fit |
|---|---|---|
| [Featuretools](https://github.com/alteryx/featuretools) | Stacks aggregations across related tables ("deep feature synthesis") | Repository archived on 8 December 2026, no longer maintained: read it for the idea, don't start on it |
| [tsfresh](https://tsfresh.readthedocs.io/en/latest/) | Computes many statistics per time series, then filters them by hypothesis test | Many short series: sensors, sessions, machines |
| [OpenFE](https://github.com/IIIS-Li-Group/OpenFE) | Generates combinations of columns and keeps the promising ones | Single flat tables |
| [AutoGluon](https://auto.gluon.ai/stable/tutorials/tabular/tabular-feature-engineering.html) | Routine handling of dates, text and categories inside an AutoML run | A quick strong baseline |

I haven't run these here. I'd use them for ideas more than for features. They don't know your prediction
moment, so nothing stops them building a leaky window, and every column they generate is one more to
monitor. If an automated feature wins, work out why, then write it by hand. The same goes for features suggested
by a language model: often good ideas, always yours to check against the four questions.

## Feature stores, and when to skip them

Back to the pace feature. In training it is a query over months of files. In production it must be
answered in milliseconds. Two pieces of code now compute "the same" number, and any difference between
them (a rounding rule, a time zone, a null) is **training/serving skew**: a model fed inputs it
wasn't trained on, with no error message.

A **feature store** exists to close that gap. It has:

- an **offline store**: full history with timestamps, for building training sets by point-in-time join;
- an **online store**: the latest value per key, for fast lookup when a request arrives;
- a **registry**: one definition per feature, with an owner and description, so teams can find and
  reuse them;
- pipelines that fill both stores from that one definition.

| Where you are | Option |
|---|---|
| Any cloud, open source | [Feast](https://docs.feast.dev/), which sits on storage you already run; [Hopsworks](https://docs.hopsworks.ai/latest/), a fuller platform |
| AWS | [Amazon SageMaker AI Feature Store](https://docs.aws.amazon.com/sagemaker/latest/dg/feature-store.html): feature groups with online and offline modes |
| Google Cloud | [Feature Store](https://docs.cloud.google.com/vertex-ai/docs/featurestore/latest/overview) on Gemini Enterprise Agent Platform (formerly Vertex AI): the offline side is your own BigQuery tables |
| Azure | [Managed feature store](https://learn.microsoft.com/en-us/azure/machine-learning/concept-what-is-managed-feature-store) in Azure Machine Learning |
| Databricks | [Databricks Feature Store](https://docs.databricks.com/aws/en/machine-learning/feature-store/), governed by Unity Catalog |
| Snowflake | [Snowflake Feature Store](https://docs.snowflake.com/en/developer-guide/snowflake-ml/feature-store/overview) |

I haven't run these here either; the table follows each product's docs. On Agent Platform, check the
[deprecations page](https://docs.cloud.google.com/vertex-ai/docs/deprecations) before following a
tutorial: the legacy store and "optimized" online serving are both due to shut down on 17 February
2027, which leaves Bigtable online serving.

Most projects don't need one. If you predict in batch, a dated table in the warehouse does the job. If
all the inputs arrive in the request, or the history is small enough to ship inside the model file, as
`ZonePairHistory` is, there is nothing to look up. I would think about a feature store when several
models share features, when online predictions need fresh aggregates, or when skew has already caused
trouble. Before that, one shared Python function called by both training and serving gets you most of the
benefit.

## Choosing features: why and how

Everything so far adds columns. Selection takes them away. The reasons, roughly in order of how
often they matter:

- **Every feature is a running cost.** It needs a pipeline, a monitor, an owner, and a plan for when
  its source changes. Ten features you understand beat a hundred you don't.
- **Fewer ways to break.** Each input is a place for leakage, skew or drift to get in.
- **Less overfitting** when rows are few relative to columns.
- **Easier explanations** and faster predictions.

More accuracy is usually the weakest reason on large tabular data, because boosted trees mostly ignore
useless columns. The experiment below shows how far "mostly" goes.

The methods come in three families, plus one:

- **Filters** score each column against the target, one at a time, usually with no model.
- **Wrappers** train a model repeatedly on different subsets and keep the best one.
- **Embedded** methods read the selection off a model as it trains: lasso weights, tree importances.
- **After training**, permutation importance and SHAP question a finished model.

Three cheap passes come before any of them. Drop columns that are constant or nearly so
(`VarianceThreshold`). Drop exact duplicates. Then look at strongly correlated groups and keep the member that
is easiest to compute and explain. In linear models a correlated group also makes the weights unstable, which
[Part 6]({{ '/blog/2026/12/28/ds-pipeline-06-regression/' | relative_url }}) and
[Part 7]({{ '/blog/2026/12/28/ds-pipeline-07-classification/' | relative_url }}) deal with.

### Filters

**Correlation and the F-test.** Pearson correlation measures straight-line association; Spearman does the
same on ranks. The F-test turns the first into a p-value: how often chance alone would give a link this
strong. `f_regression` is for a numeric target. `f_classif`, better known as **ANOVA** (analysis of variance),
asks whether a numeric feature's mean differs between classes.

**Chi-squared** compares the counts in a table of category against class with the counts you'd expect if the two
were unrelated. It is for categorical features and a categorical target.

**Mutual information** measures how much knowing one variable reduces uncertainty about the other. It catches
any shape of relationship, including curves the F-test can't see:

$$
I(X; Y) = \sum_{x, y} p(x, y) \, \ln \frac{p(x, y)}{p(x)\, p(y)}
$$

It is zero when the two are independent. The *estimate* from a sample is another matter, as you'll see.

**Information value** belongs to yes/no targets and gets its own treatment below.

All filters share a blind spot. They look at columns one at a time, so they keep ten copies of the same good
feature and can drop one that is useful only in combination.

### Wrappers

**Forward selection** starts empty and adds the feature that helps most, one at a time. **Backward elimination**
starts full and removes the least useful. **RFE** (recursive feature elimination) is a faster backward
version: train, drop whatever the model ranks lowest, repeat. **RFECV** adds cross-validation to choose how many
to keep.

**Boruta** asks a cleverer question: is this feature better than noise? It adds a shuffled copy of every
column (a "shadow"), trains a random forest, and records whether each real column beats the *best* shadow. After
many rounds, a feature is kept if it wins more often than luck allows. It aims to find every relevant feature,
redundant ones included, rather than the smallest useful set. The experiment below uses my own short version
of that idea (20 rounds, then a binomial test), without the published algorithm's step-by-step removal of
rejected columns. The [Boruta paper](https://www.jstatsoft.org/article/view/v036i11) has the full procedure.

### Embedded

**Lasso** adds a penalty on the absolute size of the weights, which pushes some to exactly zero. Scale first, or
the penalty punishes features for their units. Among correlated features it picks one almost arbitrarily.
**Elastic net** mixes in a squared penalty, which spreads weight across the group instead. See
[ML Atlas: Regularization](https://yaksh-patel.github.io/ml-guide/#reg).

**Tree importance** comes in two kinds. *Split count* is how often a feature was used. *Gain* is how much it
reduced the training loss. Both are measured on training data, so both reward overfitting, and both favour columns
with many distinct values, which offer more places to cut. LightGBM's scikit-learn wrapper reports split count
[by default](https://lightgbm.readthedocs.io/en/latest/pythonapi/lightgbm.LGBMRegressor.html); set
`importance_type="gain"` if you want gain.

### After training

**Permutation importance** shuffles one column in *held-out* data and measures how much worse the model
gets. It uses the metric you care about, and works with any model.

**SHAP** splits each prediction into a contribution per feature. Averaging the absolute contributions gives a
ranking. It says how much the model *uses* a feature, which is a different thing from whether using it *helps*.
[Part 9]({{ '/blog/2026/12/28/ds-pipeline-09-tuning-final-model/' | relative_url }}) uses it for what it is
best at, explanation.

### Compressing instead of choosing

**Dimensionality reduction** takes many columns and makes a few new ones that carry most of their information. PCA
(principal component analysis) builds weighted sums that capture the most variance. It suits dozens of correlated
sensor readings, or embeddings that are too wide.

The price is that every original column is still needed at prediction time, and each new one is a blend that is
hard to explain. PCA also never looks at the target, so a low-variance column that predicts well can be squeezed
out. If you want fewer pipelines to run, select. If you want fewer, less correlated inputs, compress.
[Part 8]({{ '/blog/2026/12/28/ds-pipeline-08-unsupervised/' | relative_url }}) covers PCA and its relatives.

## Ten planted noise columns

To see who can be fooled, I gave the methods 32 candidates. Twenty-two are real: the shared 14, the six
geometry columns, the pace and the month. Ten are noise that can't possibly help: three from a normal
distribution, two uniform, two with five random levels, and shuffled copies of the pickup zone, the hour and
the route's usual minutes. The shuffled copies are the nastiest, because one at a time they look exactly like
real columns.

Each method then used its natural keep-or-drop rule, first on 2,000 training rows (averaged over five random
draws), then on 30,000 (one draw). "Kept" is how many of the 32 columns survived and "Noise" how many of the ten
planted ones were among them. MAE is the validation error of a LightGBM trained on what was kept, averaged over
three seeds.

With 2,000 training rows:

| Method and its rule | Kept | Noise | April MAE (min) |
|---|---:|---:|---:|
| Permutation, mean above 2 sd | 14.0 | 0.4 | 4.24 |
| Boruta | 13.2 | 0.0 | 4.38 |
| F-test, p < 0.05 | 18.4 | 1.2 | 4.34 |
| RFECV, ranking by gain | 22.8 | 8.6 | 4.31 |
| Mutual information > 0 | 22.4 | 4.8 | 4.46 |
| Lasso, weight not zero | 27.4 | 7.8 | 4.29 |
| Tree split count > 0 | 30.4 | **10** | 4.30 |
| Tree gain > 0 | 30.4 | **10** | 4.30 |
| Mean absolute SHAP > 0 | 30.4 | **10** | 4.30 |
| *No selection, all 32* | 32 | 10 | 4.31 |
| *The 22 real ones only* | 22 | 0 | 4.23 |

With 30,000 training rows:

| Method and its rule | Kept | Noise | April MAE (min) |
|---|---:|---:|---:|
| Permutation, mean above 2 sd | 19 | 0 | 3.89 |
| Boruta | 18 | 0 | 3.91 |
| F-test, p < 0.05 | 21 | 0 | 4.04 |
| RFECV, ranking by gain | 14 | 0 | 3.91 |
| Mutual information > 0 | 25 | 5 | 3.91 |
| Lasso, weight not zero | 28 | 7 | 3.92 |
| Tree split count > 0 | 31 | **10** | 3.93 |
| Tree gain > 0 | 31 | **10** | 3.93 |
| Mean absolute SHAP > 0 | 31 | **10** | 3.93 |
| *No selection, all 32* | 32 | 10 | 3.93 |
| *The 22 real ones only* | 22 | 0 | 3.90 |

Five things to take from it.

- **Tree importance and SHAP let everything through.** All ten noise columns got splits, gain and
  SHAP credit, at both sizes. SHAP faithfully reports that the model uses the noise. Use these scores to rank, never as a
  yes/no test against zero.
- **The F-test let little noise in, and dropped the hour.** The hour's effect goes down, up and down again,
  so its straight-line correlation is close to zero. That one omission made the F-test the *worst* selector at 30,000
  rows, 4.04 against 3.93 for doing nothing.
- **Permutation importance did best at both sizes, with a head start.** It measured importance on 10,000 of the
  100,000 April rows that the MAE is then scored on. No other method saw an April duration, so its lead is partly
  flattered. A stricter test would permute on rows held out of training, as the elbow below does.
- **Boruta never let noise in, and was too strict on small data.** At 2,000 rows it dropped the hour in all five
  draws, and paid for it.
- **More rows helped some methods and not others.** RFECV went from 8.6 noise columns to none. Lasso and mutual
  information barely moved: noise estimates shrink with more data, but they don't become zero.

Now the price of ten useless columns: 0.07 minutes of error at 2,000 rows, and 0.04, about two seconds, at 30,000. Boosted trees
shrug off noise. At 30,000 rows, losing one good feature cost four times as much as keeping ten bad ones. When in doubt about accuracy
alone, keep the feature; the case for removing it is the running cost.

I ran forward selection on one 2,000-row draw only. It kept six features, all real, and scored 4.28 against 4.32 for no
selection on that draw. It also took over two minutes, against ten seconds or less for permutation importance.

### The best tests compare against noise

What the good performers share is a reference point. The F-test compares with chance, permutation importance with
the spread between shuffles, and Boruta with shuffled copies. The rules that failed only ask whether a score
is above zero, and noise is nearly always above zero.

You can borrow the trick for any method: **plant a few random columns and be suspicious of everything that ranks
below the best of them.** It costs a few lines and I would do it on every project.

```python
import lightgbm as lgb
from sklearn.inspection import permutation_importance

rng = np.random.default_rng(1)
COLS = NUM + ["geo_miles", "pace_last_hour"]

def with_noise(d, n):
    d = d.sample(n, random_state=SEED)
    X = d[COLS].copy()
    for i in (1, 2, 3):
        X[f"noise_normal_{i}"] = rng.normal(size=n)
    for c in ("hour", "pair_median_min"):
        X[f"noise_shuffled_{c}"] = rng.permutation(X[c].to_numpy())
    return X, d["duration_min"]

(Xt, yt), (Xv, yv) = with_noise(trp, 30_000), with_noise(vap, 10_000)
m = lgb.LGBMRegressor(objective="l1", n_jobs=2, verbose=-1, random_state=SEED)
m.fit(Xt, yt)

pi = permutation_importance(m, Xv, yv, scoring="neg_mean_absolute_error",
                            n_repeats=5, random_state=SEED)
score = pd.Series(pi.importances_mean, Xt.columns).sort_values(ascending=False)
bar = score[score.index.str.startswith("noise_")].max()
print(score[score > bar])                           # what survives
```

That is a shortened version. The full comparison is in `parts/part05_selection.py` in the
[companion repo](https://github.com/Yaksh-Patel/ds-pipeline-nyc-taxi).

## How many to keep: the elbow

Ranking is half the job. The other half is where to stop. I ranked the features inside the training months:
fit on January and February, permute on March, drop the least useful, refit, repeat. April played no part in
the ranking. Then I trained on the best 1, 2, 3 and so on, and scored each on April.

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds05-elbow.html %}</div>
  <figcaption>Real errors, averaged over three seeds with 60,000 training rows. Most of the value is in the first four features.</figcaption>
</figure>

| Features kept | April MAE (min) |
|---:|---:|
| 1 | 4.96 |
| 3 | 4.20 |
| 5 | 3.98 |
| 10 | 3.89 |
| 18 | 3.87 |
| 32, noise included | 3.89 |

Going from one feature to four (the route's usual minutes, the distance between zones, the pace and the hour)
delivers 86% of all the improvement there is. Ten come within 0.02 minutes, about one second, of the best. I
would ship the ten. The rule I use is the smallest set whose validation error is within noise of the best, or
within an amount nobody would notice, whichever is larger.

That is what I would do if this model were the whole project. The series itself stays with the shared 14
columns for the reasons given at the start: one fixed model for every part, and no live feed for the pace.

The ranking also has surprises. `pair_median_miles`, one of the shared history features, came
16th, because the geometry does its job. `is_weekend` finished below a noise column, since
`dow` already contains it.

## Where selection goes wrong

Four ways a selection can mislead you, each measured on the taxi data or on pure noise.

### When features overlap, importance lies

Correlated features share credit, and shared credit misleads. Three of the taxi features all measure how long the
route is: `pair_median_min`, `pair_median_miles` and `geo_miles`, with rank correlations between 0.90 and 0.96.
Here is the validation error added by shuffling each one:

| Shuffled | MAE increase, minutes |
|---|---:|
| `pair_median_min`, when it is the only one in the model | 6.32 |
| `pair_median_min`, with the other two present | 4.11 |
| `geo_miles`, with the other two present | 2.76 |
| `pair_median_miles`, with the other two present | 0.03 |
| All three shuffled together | 7.47 |

`pair_median_min` lost a third of its importance without becoming any less informative. `pair_median_miles` looks
worthless, although it has a 0.95 rank correlation with the best feature in the table. With enough copies of the
same signal, every one of them can look unimportant, and dropping them all would wreck the model.

So never drop several "unimportant" features at once on the strength of one ranking. Remove one, refit, look
again, which is what recursive elimination does. Or group the correlated columns and permute the group together.
scikit-learn has a [worked example](https://scikit-learn.org/stable/auto_examples/inspection/plot_permutation_importance_multicollinear.html)
of the clustering approach. Low importance says "not needed by this model, given the others". It says nothing
about cause.

### Selecting outside cross-validation

Selection learns from the target, so it is part of the model, and it must be refitted on each training fold.
Choosing features on all the data and cross-validating afterwards is an easy mistake to make and a hard one to
spot in the result. The demonstration uses pure noise: 200 rows, 5,000 random columns, and labels that have
nothing to do with them. **AUC** is the chance that a random positive is ranked above a random negative, so the
honest answer is 0.5.

```python
from sklearn.feature_selection import SelectKBest, f_classif
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score

A, t = np.random.default_rng(0).normal(size=(200, 5_000)), np.repeat([0, 1], 100)
cv, clf = StratifiedKFold(5, shuffle=True, random_state=0), LogisticRegression(max_iter=1000)

# WRONG: the selector has seen every label
picked = SelectKBest(f_classif, k=20).fit_transform(A, t)
print(cross_val_score(clf, picked, t, cv=cv, scoring="roc_auc").mean())

# RIGHT: refitted inside each fold
pipe = make_pipeline(SelectKBest(f_classif, k=20), clf)
print(cross_val_score(pipe, A, t, cv=cv, scoring="roc_auc").mean())
```

Averaged over 20 such datasets, the wrong order scores 0.89 and the right one 0.51. An impressive model, made of
nothing. The `Pipeline` is the fix, as it is for scaling and imputing.

### Stability selection, and what it misses

A selection that changes completely when you change the sample isn't telling you much.
**[Stability selection](https://arxiv.org/abs/0809.2932)** makes that visible: run the selector on many random
halves of the data and keep the features chosen most of the time. I ran the lasso on 100 random halves of 2,000
rows with a cut-off of 80%. Nine features passed. Eight were real, among them the usual minutes, the pace and
`geo_miles`. The ninth was the shuffled hour, chosen in 91% of the halves.

How does noise pass a stability test? All 100 halves come from the same 2,000 rows. If the shuffled
hour happens to line up slightly with duration in those rows, every half inherits the coincidence. Resampling
shows how sensitive your choice is to *which of your rows* you used. It can't tell you that your rows are unlucky.
For that you need fresh data, which is why the validation month exists. (I also used the lasso penalty that
cross-validation picks for prediction, which tends to let extra variables in. Selection wants a stronger one.)

### Information value, and how it flatters noise

If your target is yes/no, you will meet **information value** (IV), standard in scorecard work. Cut the feature
into bins. For each bin compute the **weight of evidence** (WoE), the log of its share of all negatives over its
share of all positives:

$$
\text{WoE}_b = \ln \frac{n_{0b} / n_0}{n_{1b} / n_1}
$$

$$
\text{IV} = \sum_b \left( \frac{n_{0b}}{n_0} - \frac{n_{1b}}{n_1} \right) \text{WoE}_b
$$

Here $$n_{0b}$$ and $$n_{1b}$$ count the negatives and positives in bin $$b$$, and $$n_0$$ and $$n_1$$ count them
overall. The usual reading is: below 0.02 useless, 0.02 to 0.1 weak, 0.1 to 0.3 medium, 0.3 to 0.5 strong, and
above 0.5 suspicious enough to check for leakage. Those cut-offs are a convention.

```python
from taxi.features import is_late                    # more than 10 minutes over the route's usual time

def woe_iv(x, positive, bins=10):
    b = pd.qcut(x, bins, duplicates="drop") if bins else x   # bins=None: already categorical
    n = pd.crosstab(b, positive) + 0.5                       # 0.5 keeps empty cells finite
    good, bad = n[0] / n[0].sum(), n[1] / n[1].sum()
    woe = np.log(good / bad)
    return woe, float(((good - bad) * woe).sum())

print(woe_iv(trp["pace_last_hour"], is_late(trp))[1])        # 0.29
```

For "is this trip late", on all the training rows, the pace scores 0.29, the hour 0.21, the day of week 0.08 and a
noise column 0.0004. That is a sensible order.

IV has the same weakness as the other "above zero" rules, and it gets worse with many bins and few positives. I
computed the IV of the *shuffled* pickup zone, one bin per zone:

| Training rows | Zones present | Late trips | IV of pure noise |
|---:|---:|---:|---:|
| 2,000 | 92 | 136 | 0.38, "strong" |
| 5,000 | 117 | 386 | 0.22, "medium" |
| 20,000 | 175 | 1,476 | 0.09, "weak" |
| 300,000 | 236 | 22,294 | 0.01, "useless" |

Score those 5,000 rows with their own WoE values and the AUC is 0.60. On April it is 0.50. So keep bins few and
well filled (at least 5% of rows each is a common rule), learn the bins and WoE from training rows only, inside
the cross-validation, and compare with a shuffled copy. Since WoE is built from the target, it is a history
feature too, with the same row-sees-itself problem as before.
[ML Atlas: Credit Risk & Scorecards](https://yaksh-patel.github.io/ml-guide/#creditrisk) covers the full scorecard
method.

## Which one when

**Building features**

| Situation | Start with |
|---|---|
| Linear model, curved effect | Spline |
| Linear model, "it depends" effect | One named interaction, plus ridge |
| Hour, weekday, month | Integer for trees; sin/cos or one-hot for the rest |
| Many-level category | History from other rows, out of fold, with a fallback |
| Events over time | Windowed counts and averages, joined as of the time they were known |
| Coordinates | Distance and bearing; grid cell plus history |
| Short text | TF-IDF, then embeddings if they earn it |
| Few rows (hundreds) | A handful of features from domain knowledge, no automated generation |

**Choosing features**

| Situation | Start with |
|---|---|
| Thousands of columns, need a first cut | Variance, duplicates, then an F-test *and* mutual information |
| Linear or logistic model | Lasso or elastic net on scaled columns, then check stability |
| Boosted trees, tens of columns | Permutation importance on held-out data, with planted noise |
| "Which of these matter at all?" | Boruta |
| Smallest set that still works | Recursive elimination, then read the elbow |
| Strongly correlated groups | Cluster them, keep one of each |
| Very few rows | Domain knowledge first; the data can't support much choosing |

**By track**

| Track | What selection means |
|---|---|
| [Regression]({{ '/blog/2026/12/28/ds-pipeline-06-regression/' | relative_url }}) | Everything above. If you will interpret coefficients, remember that p-values computed after selecting on the same data are too optimistic. |
| [Classification]({{ '/blog/2026/12/28/ds-pipeline-07-classification/' | relative_url }}) | The same, with ANOVA, chi-squared and IV as filters. "Enough data" is counted in rows of the rarer class. |
| [Unsupervised]({{ '/blog/2026/12/28/ds-pipeline-08-unsupervised/' | relative_url }}) | There is no target, so none of the supervised scores apply. Drop constant and duplicate columns, thin out correlated groups (three copies of length count triple in a distance), and choose columns by what you want the groups to mean. |

## Mistakes I'd watch for

1. **Filtering a window on when the event began** instead of when its outcome became known.
2. **Letting a training row into its own aggregate.** Compare the feature's error on train and on validation: a wide
   gap gives it away.
3. **Rolling before shifting.** Write `shift(1).rolling(k)`, in that order.
4. **Trusting default importance.** Split count kept every noise column I planted.
5. **Dropping a feature because its correlation is near zero.** The F-test threw away the hour.
6. **Dropping a whole correlated group** because each member looked unimportant.
7. **Selecting on all the data, then cross-validating.**
8. **Writing the feature twice,** once in SQL for training and once in Python for serving.

## Checklist

- Every feature has a one-line reason and a known source.
- Every feature passes both time questions: it exists at prediction time, with this value.
- Aggregates use past rows only, and training rows never see themselves.
- Windows are joined on the time the value became known, including feed delay.
- Unseen categories and empty histories have a defined fallback.
- Anything fitted (encoders, histories, selectors) sits inside the pipeline.
- Training and serving call the same code.
- Constants and duplicates are gone, and correlated groups are known.
- A few planted noise columns set the bar for importance.
- Importance was measured on held-out data.
- The number of features was chosen from an elbow on validation, not on test.
- What was dropped, and why, is written down.

## Go deeper

- [scikit-learn: Feature selection](https://scikit-learn.org/stable/modules/feature_selection.html): the filters and wrappers used here, with the API.
- [scikit-learn: Time-related feature engineering](https://scikit-learn.org/stable/auto_examples/applications/plot_cyclical_feature_engineering.html): sin/cos, splines and interactions on bike demand, at length.
- [Feast: Point-in-time joins](https://docs.feast.dev/getting-started/concepts/point-in-time-joins): a short explanation of the join as a feature store does it.
- [Guyon and Elisseeff, 2003](https://www.jmlr.org/papers/v3/guyon03a.html): the classic introduction to variable selection.
- [Kursa and Rudnicki, 2010](https://www.jstatsoft.org/article/view/v036i11): the Boruta paper.
- [ML Atlas: Explainability](https://yaksh-patel.github.io/ml-guide/#explain): SHAP, permutation and their limits.

You now have features you can defend. Pick the track that matches your target. A number to predict:
[Part 6, Regression]({{ '/blog/2026/12/28/ds-pipeline-06-regression/' | relative_url }}). A category or a yes/no:
[Part 7, Classification]({{ '/blog/2026/12/28/ds-pipeline-07-classification/' | relative_url }}). No target at all:
[Part 8, Unsupervised]({{ '/blog/2026/12/28/ds-pipeline-08-unsupervised/' | relative_url }}). Each stands on its own,
and they all meet again at Part 9.

