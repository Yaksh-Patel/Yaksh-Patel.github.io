---
title: "Part 12: CI/CD and automation"
date: 2026-12-28
categories: [ml-systems]
tags: [data-science-pipeline, ci-cd, testing, github-actions]
series: ds-pipeline
part: 12
series_child: true
read_time: 30
excerpt: "Tests that catch real bugs, a gate that decides if a retrained model may ship, and the automation that runs both: CI, CD and continuous training, step by step."
---

In [Part 11]({{ '/blog/2026/12/28/ds-pipeline-11-cloud-deployment/' | relative_url }}) you
put a model into service by hand. That works once. The second time, someone forgets a step.
This part turns those steps into code that runs by itself. You come in with a trained
pipeline that predicts taxi trip duration at pickup, an API around it and a way to deploy
it. You leave with tests that catch real mistakes, a workflow that runs them on every
change, a script that decides whether a retrained model may replace the current one, and a
release process with an undo button. If you took Part 7 or 8,
[this section says what changes for you](#if-you-came-from-the-classification-or-unsupervised-track).

<aside class="in-short" aria-label="In short" markdown="1">

**In short**

- I planted eight bugs. The tests caught seven, and the eighth needed a new test. [Break the code on purpose](#run-them-then-break-the-code-on-purpose)
- All 43 tests pass in about 10 seconds. [Run them](#run-them-then-break-the-code-on-purpose)
- The gate let through a retrained model that was better by 0.092 minutes, interval 0.080 to 0.104. [The gate](#the-gate-champion-against-challenger)
- It blocked one trained on damaged data. The average moved only from 4.40 to 4.48, but the error on Brooklyn trips was up 116%. [The gate](#the-gate-champion-against-challenger)
- The Airflow schedule, the deploy workflow and the Terraform file were not run. [Let the pipeline train](#let-the-pipeline-train), [Ship with a way back](#ship-with-a-way-back), [Infrastructure as code](#infrastructure-as-code)

</aside>

<details class="toc" markdown="1">
<summary>On this page</summary>

* toc
{:toc}

</details>

## Three automations: CI, CD and CT

**Continuous integration (CI)** means every proposed code change is checked automatically
before it joins the main version of the code. The checks are mostly tests.

**Continuous delivery (CD)** means every version that passes is packaged and can be released
by an automated, repeatable process. If a person still presses the button, it is delivery. If
nobody does, it is continuous *deployment*. Both are shortened to CD.

**Continuous training (CT)** is the one ordinary software doesn't have. A web app that nobody
touches keeps working. A model that nobody touches gets worse, because the world it learned
from moves on. So there is a second way for a new version to appear: no code changed, the
data did, and a pipeline trained a new model.

Google's guide to
[MLOps pipelines](https://docs.cloud.google.com/architecture/mlops-continuous-delivery-and-automation-pipelines-in-machine-learning)
puts the difference well: in ML, CI also tests data and models, and CD delivers a whole
training pipeline as well as a service. (MLOps is the practice of running machine learning
systems reliably, as DevOps is for software.)

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds12-loops.html %}</div>
  <figcaption>Two ways in, two gates, one way out. Code changes enter on the left; data changes enter on the right.</figcaption>
</figure>

Two things in that picture are easy to miss. A code change that touches features or
training doesn't go straight to production: it has to produce a new model, and that model
faces the same gate as any other. And both gates have a "no" that leaves the current model
running. Doing nothing must always be a safe result.

## What can break, and which test sees it

A normal program breaks loudly. An ML system can be badly wrong while every request returns
200 OK. To see how badly, I took the finished duration model, left it untouched, and made
small mistakes in the inputs, the kind a serving layer makes. Then I scored the 100,000 May
2024 trips. MAE is the mean absolute error, the average miss in minutes.

{% include run-label.html run="yes" %}

| Mistake in the inputs | MAE on May 2024 (min) | Change (min) |
|---|---:|---:|
| None | 4.30 | |
| Missing `passenger_count` filled with 0 | 4.33 | +0.03 |
| Weekday counted from Sunday instead of Monday | 4.47 | +0.17 |
| Pickup and drop-off swapped | 4.81 | +0.51 |
| Hour sent in UTC instead of New York time | 5.49 | +1.19 |
| Borough names in lower case | 6.48 | +2.17 |

Nothing crashed in any row. For scale, a plain lookup table (the route's median time, learned
from January to March) scores 5.59. A time zone mistake throws away nearly everything the
model adds, and lower-case names are worse than having no model. This is **training/serving
skew**: the same feature computed differently in two places.

No single kind of test finds all of this, so you need several, each cheap at what it does.

| Test | Question it answers | What it needs, and when to run it |
|---|---|---|
| Code (unit) test | Does this function do what its name says? | Tiny hand-made inputs. Every change |
| Data test | Is the data what the code assumes? | A schema and a few bad rows. Every change, and every new batch |
| Feature test | Same feature in training and in service? | A small fitted pipeline. Every change |
| Model test | Good enough, and sensible? | A trained model and held-out data. Every new model |
| Contract test | Does the API accept and return what callers expect? | The service in memory. Every change |
| Smoke test | Is the deployed thing alive? | The real address. Every release |

[Part 10]({{ '/blog/2026/12/28/ds-pipeline-10-packaging/' | relative_url }}) covers contract
tests with the API itself. The rest are below. They are written for
[pytest](https://docs.pytest.org/en/stable/how-to/fixtures.html), the usual Python test
runner: any function named `test_...` runs, and a failed `assert` fails the test.

## Test data you can commit

CI runs on a fresh machine that has never seen your data. Three ways round it:

1. **Synthetic data**, made by a seeded function. Small and private, and you know the truth
   behind it because you wrote it.
2. **A small real sample** in the repository. More realistic, but check it for personal data
   first, and remember Git keeps it forever.
3. **Read access to a bucket.** Fine for a nightly job. Slow and fragile on every pull request.

I use the first for tests that must always run, and the real files where they exist. Here is
the generator, in `tests/synthetic.py`. It puts ten zones on a line and makes the evening
rush slow, so a working model has something to find:

```python
import numpy as np
import pandas as pd


def make_trips(n: int = 4_000, seed: int = 0) -> pd.DataFrame:
    """Trips between ten made-up zones on a line; the evening rush is slower."""
    r = np.random.default_rng(seed)
    pu, do = r.integers(1, 11, n), r.integers(1, 11, n)
    at = pd.Timestamp("2024-01-01") + pd.to_timedelta(r.integers(0, 28 * 24 * 60, n), unit="min")
    miles = (np.abs(pu - do) + 0.5) * r.normal(1, 0.05, n)
    mph = np.where((at.hour >= 16) & (at.hour < 19), 8.0, 14.0)
    d = pd.DataFrame(
        {
            "pickup_at": at,
            "duration_min": np.clip(miles / mph * 60 * r.lognormal(0, 0.15, n), 1, 180),
            "trip_distance": miles,
            "passenger_count": np.where(r.random(n) < 0.05, np.nan, r.integers(1, 5, n)),
            "VendorID": r.integers(1, 3, n),
            "RatecodeID": 1.0,
            "PULocationID": pu,
            "DOLocationID": do,
            "payment_type": 1,
            "pu_borough": np.where(pu <= 7, "Manhattan", "Queens"),
            "do_borough": np.where(do <= 7, "Manhattan", "Queens"),
            "hour": at.hour,
            "dow": at.day_of_week,
            "month": at.month,
        }
    )
    d["fare_amount"] = 3 + 3 * d["trip_distance"]
    d["is_weekend"] = (d["dow"] >= 5).astype(int)
    d["is_night"] = ((d["hour"] >= 22) | (d["hour"] < 6)).astype(int)
    return d
```

The shared **fixtures** (things pytest builds once and hands to any test that names them)
live in `tests/conftest.py`:

```python
import os

import joblib
import pandas as pd
import pytest
from synthetic import make_trips

from taxi.data import PROCESSED, TEST, load
from taxi.model import ARTIFACTS, make_pipeline


@pytest.fixture(scope="session")
def trips() -> pd.DataFrame:
    return make_trips()


@pytest.fixture(scope="session")
def small_model(trips):
    """The real pipeline, with fewer trees, fitted on synthetic trips."""
    return make_pipeline(n_estimators=60, num_leaves=15).fit(trips, trips["duration_min"])


def _need(path):
    if not path.exists():
        (pytest.fail if os.getenv("REQUIRE_DATA") else pytest.skip)(f"needs {path.name}")


@pytest.fixture(scope="session")
def may() -> pd.DataFrame:
    _need(PROCESSED / f"trips_{TEST[0]}.parquet")
    return load(TEST)


@pytest.fixture(scope="session")
def shipped_model():
    """The artefact that would be deployed, not a fresh fit."""
    _need(ARTIFACTS / "duration_model.joblib")
    return joblib.load(ARTIFACTS / "duration_model.joblib")
```

`REQUIRE_DATA` matters. A skipped test looks almost like a passed one, and a suite where the
important tests have skipped for months looks healthy. On the machine that does have the
data, set `REQUIRE_DATA=1` and a missing file becomes a failure.

## Test the data

Two different things get tested here: the *code* that cleans, and the *data* that arrives.

For the code, make a raw file with one good row and one bad row, run the real cleaning SQL on
it, and expect one row back. No taxi download needed:

```python
import pandas as pd
import pandera.pandas as pa
import pytest

from taxi import data


def raw_row(**changes) -> dict:
    ok = {
        "tpep_pickup_datetime": pd.Timestamp("2024-01-10 08:00"),
        "tpep_dropoff_datetime": pd.Timestamp("2024-01-10 08:15"),
        "trip_distance": 2.0, "passenger_count": 1, "VendorID": 1, "RatecodeID": 1,
        "PULocationID": 1, "DOLocationID": 2, "payment_type": 1, "fare_amount": 12.0,
        "extra": 0.0, "tolls_amount": 0.0, "congestion_surcharge": 2.5, "Airport_fee": 0.0,
        "tip_amount": 2.0, "total_amount": 16.5,
    }
    return ok | changes


BAD_ROWS = {
    "refund": raw_row(fare_amount=-12.0, total_amount=-16.5),
    "stray date": raw_row(
        tpep_pickup_datetime=pd.Timestamp("2009-01-01 08:00"),
        tpep_dropoff_datetime=pd.Timestamp("2009-01-01 08:15"),
    ),
    "meter left on": raw_row(tpep_dropoff_datetime=pd.Timestamp("2024-01-11 07:59")),
    "never moved": raw_row(trip_distance=0.0),
}


@pytest.fixture
def raw_folder(tmp_path, monkeypatch):
    """A raw folder with a two-zone lookup; the test decides what trips go in it."""
    pd.DataFrame({"LocationID": [1, 2], "Borough": ["Queens", "Bronx"], "Zone": ["A", "B"]}).to_csv(
        tmp_path / "taxi_zone_lookup.csv", index=False
    )
    monkeypatch.setattr(data, "RAW", tmp_path)
    return tmp_path


@pytest.mark.parametrize("name", BAD_ROWS)
def test_cleaning_drops_bad_rows_and_keeps_good_ones(raw_folder, name):
    pd.DataFrame([raw_row(), BAD_ROWS[name]]).to_parquet(raw_folder / "yellow_tripdata_2024-01.parquet")
    out = data.build("2024-01")
    assert len(out) == 1
    assert out["duration_min"].item() == 15
    assert out["pu_borough"].item() == "Queens"
```

`parametrize` runs the test once per bad row, so a failure names the rule that broke. Each bad
row is a quirk that really occurs in these files. When a new one turns up, add a row here
before you fix the code. That is how a test suite learns.

For the data, write down what you assume as a **schema** and check each new batch against it.
[Part 3]({{ '/blog/2026/12/28/ds-pipeline-03-raw-data/' | relative_url }}) covers data
contracts and the tools; this one uses [Pandera](https://pandera.readthedocs.io/en/stable/):

```python
CONTRACT = pa.DataFrameSchema(
    {
        "duration_min": pa.Column(float, pa.Check.in_range(1, 180)),
        "trip_distance": pa.Column(float, pa.Check.in_range(0, 100, include_min=False)),
        "PULocationID": pa.Column(int, pa.Check.in_range(1, 265)),
        "DOLocationID": pa.Column(int, pa.Check.in_range(1, 265)),
        "hour": pa.Column(int, pa.Check.in_range(0, 23)),
        "dow": pa.Column(int, pa.Check.in_range(0, 6)),
        # missing is allowed, but a jump past 25% means something changed upstream
        "passenger_count": pa.Column(
            float, pa.Check(lambda s: s.isna().mean() < 0.25, ignore_na=False), nullable=True
        ),
    },
    coerce=True,
)


def test_contract_accepts_good_trips(trips):
    CONTRACT.validate(trips)


@pytest.mark.parametrize(
    "column, value", [("duration_min", -3.0), ("PULocationID", 999), ("passenger_count", float("nan"))]
)
def test_contract_rejects_broken_trips(trips, column, value):
    with pytest.raises(pa.errors.SchemaError):
        CONTRACT.validate(trips.assign(**{column: value}))


def test_real_month_meets_the_contract(may):
    CONTRACT.validate(may)
```

Test that the contract *rejects* things, as well as that it accepts them. A check with a typo
accepts everything, and you would never know. In a real project the schema lives in `src/`, so
the training pipeline runs the same check on each new month before it trains.

## Test the features

This is where ML bugs hide, and where a few lines of test pay best. The pipeline's history step
learns each route's usual time from training trips; if it is wrong, the model quietly learns
from wrong numbers. Start with arithmetic you can do in your head:

```python
import numpy as np
import pandas as pd

from taxi.data import AT_PICKUP, NOT_YET_KNOWN
from taxi.features import ZonePairHistory


def test_route_median_matches_hand_arithmetic():
    d = pd.DataFrame(
        {
            "PULocationID": [1, 1, 1, 1],
            "DOLocationID": [2, 2, 2, 3],
            "duration_min": [10.0, 12.0, 50.0, 7.0],
            "trip_distance": [2.0, 2.2, 2.4, 1.0],
        }
    )
    out = ZonePairHistory(min_trips=3).fit(d).transform(d)
    assert out["pair_median_min"].tolist() == [12, 12, 12, 11]  # 1->3 is rare: zone 1's median
    assert out["pair_median_miles"].tolist()[:3] == [2.2, 2.2, 2.2]


def test_unseen_zone_falls_back_instead_of_failing(trips):
    h = ZonePairHistory().fit(trips)
    out = h.transform(trips.head(1).assign(PULocationID=264, DOLocationID=265))
    assert out["pair_median_min"].item() == trips["duration_min"].median()
    assert out[["pair_median_miles", "pu_median_min", "do_median_min"]].notna().all(axis=None)
```

The 50-minute trip is there on purpose: the mean of the first route is 24, so the test can
tell a median from a mean. Choose inputs where a wrong answer looks different.

Next, two tests I would put in every project:

```python
def test_prediction_ignores_everything_unknown_at_pickup(small_model, trips):
    """The leakage test: scramble what we cannot know yet, and nothing may move."""
    unknown = [c for c in [*NOT_YET_KNOWN, "duration_min"] if c in trips]
    scrambled = trips.assign(**{c: -999.0 for c in unknown})
    np.testing.assert_array_equal(small_model.predict(scrambled), small_model.predict(trips))
    small_model.predict(trips[AT_PICKUP])  # and it runs without those columns at all


def test_one_row_at_a_time_equals_the_whole_batch(small_model, trips):
    """Offline we score a table; online, one JSON body at a time. Same answer?"""
    rows = trips[AT_PICKUP].head(50)
    one_by_one = [
        small_model.predict(pd.DataFrame([rec]).astype({"passenger_count": float}))[0]
        for rec in rows.to_dict("records")
    ]
    np.testing.assert_allclose(one_by_one, small_model.predict(rows))
```

The first is a **leakage** test. Leakage means using information at training time that won't
exist at prediction time; here, the metered distance or the fare. The second finds code
that depends on the rest of the table: a scaler refitted at prediction time, a rank within the
batch, a category code that depends on which rows are present. All of those work in a notebook
and fail one request at a time.

The strongest skew test builds features twice, once by the training route and once by the
service's route, and compares them. Part 10's service tests include one: 5,000 real May trips
go through the API's own feature code and must equal the columns the training SQL made. The
time zone, weekday and borough mistakes in the table above are what it is for.

## Test the model

Code is right or wrong. A model is only good enough or not, so its tests are limits and
behaviours instead of exact answers. Four kinds are worth writing.

**Minimum quality against a baseline.** An absolute ceiling, plus a margin over the simplest
thing that could work:

```python
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error as mae


def test_minimum_quality(shipped_model, may):
    h = shipped_model.named_steps["history"]
    model = mae(may["duration_min"], shipped_model.predict(may))
    route = mae(may["duration_min"], h.transform(may)["pair_median_min"])
    assert model < 4.6, "worse than the agreed ceiling, in minutes"
    assert model < 0.85 * route, "not worth running over a lookup table"
```

The real numbers are 4.30 for the model and 5.50 for the lookup table inside it, so it
passes at 78% of the baseline's error. (This lookup table has seen April as well, which is
why it beats the 5.59 above.) Set limits with a little room, close enough to notice a real
drop. A limit nobody could fail tests nothing.

**Slices.** An average hides groups. Check each group you care about:

```python
def test_no_slice_is_worse_than_the_lookup_table(shipped_model, may):
    d = shipped_model.named_steps["history"].transform(may)
    d["err"] = (d["duration_min"] - shipped_model.predict(may)).abs()
    d["base"] = (d["duration_min"] - d["pair_median_min"]).abs()
    d["part_of_day"] = pd.cut(d["hour"], [-1, 5, 9, 15, 19, 23]).astype(str)
    for by in ("pu_borough", "part_of_day", "is_weekend"):
        g = d.groupby(by).agg(n=("err", "size"), err=("err", "mean"), base=("base", "mean"))
        g = g[g["n"] >= 500]
        assert (g["err"] < g["base"]).all(), f"\n{g}"
```

Trips starting in Manhattan have an MAE of 3.73 minutes; in Brooklyn it is 9.60. Both beat
their baselines, so the test passes, but you would want to know. The 500-row floor also
hides something: the Bronx has only 303 trips in this sample and is never judged. When a group
is too small to test and too important to ignore, gather more rows for it.

**Invariance.** Change something that shouldn't matter, and the answer should barely move.
**Direction.** Change something whose effect you know, and it should move the right way. Both
come from [CheckList](https://aclanthology.org/2020.acl-main.442/), a paper on testing language
models, and they carry over well to tables:

```python
def test_invariance_passenger_count_barely_matters(shipped_model, may):
    d = may.sample(5_000, random_state=0)
    one, four = (shipped_model.predict(d.assign(passenger_count=float(k))) for k in (1, 4))
    assert np.median(np.abs(one - four)) < 1.0


def test_direction_evening_rush_is_slower_than_4am(shipped_model, may):
    d = may.query("pu_borough == 'Manhattan' and do_borough == 'Manhattan'").sample(5_000, random_state=0)
    d = d.assign(dow=2, is_weekend=0)
    rush = shipped_model.predict(d.assign(hour=17, is_night=0))
    night = shipped_model.predict(d.assign(hour=4, is_night=1))
    assert (rush > night).mean() > 0.95
```

Going from one passenger to four moves the typical prediction by 0.59 minutes. That is inside
my limit of 1, though more than I'd have guessed for something that shouldn't slow a taxi
down. The direction test is clean: all 5,000 Manhattan trips are predicted slower at 5pm than
at 4am, by a median of 5.5 minutes. Notice that `is_night` changes along with `hour`. If you move
one feature and forget the ones derived from it, you are testing a trip that can't exist.

Two cheap checks finish the set: training twice with the same seed gives the same model, and
predictions are finite and physically possible (here between 1.2 and 91.7 minutes).

<div class="old-anchor" id="if-your-model-isnt-a-regression"></div>

## If you came from the classification or unsupervised track

The model tests above are for a regression. The table also covers forecasts and text systems.

| Your model | What changes in these tests |
|---|---|
| Classifier | Quality limit on PR AUC (area under the precision–recall curve) or cost at your threshold; test that the average predicted probability is close to the real rate; fail if the share flagged jumps |
| Clustering | Seed it; refit on a resample and compare the groupings (adjusted Rand index); check no cluster is nearly empty; check the same input gets the same label number |
| Anomaly detector | Plant known odd rows and require them near the top; limit the share flagged |
| Forecast | Always test on dates after training; baseline is "same as last week" |
| Text or LLM (large language model) system | Small fixed set of questions with checkable answers; invariance to rewording; expect some randomness, so assert on pass rates |

## Run them, then break the code on purpose

On my machine, with the taxi files present, all 43 tests pass in about 10 seconds. In a clean
copy with no data and no model, as CI sees it:

{% include run-label.html run="yes" %}

```text
tests/test_data.py ..........s                                           [ 25%]
tests/test_features.py .......                                           [ 41%]
tests/test_model_quality.py ...sssss                                     [ 60%]
tests/test_service.py ................s                                  [100%]

SKIPPED [1] tests/test_data.py:97: needs trips_2024-05.parquet
SKIPPED [1] tests/test_model_quality.py:36: needs duration_model.joblib
...
=================== 36 passed, 7 skipped, 1 warning in 2.47s ===================
```

Passing tests prove little until you have seen them fail. So I planted eight bugs in a
temporary copy of the code, one at a time, and ran the data, feature and model tests against
each. This is **mutation testing**, done by hand:

```python
MUTANTS = {
    "refunds kept": ("data.py", "AND fare_amount > 0 AND total_amount > 0", ""),
    "weekday off by one": ("data.py", "isodow(tpep_pickup_datetime) - 1 AS dow",
                           "isodow(tpep_pickup_datetime) AS dow"),
    # ... six more; the full script is parts/part12_mutants.py
}
```

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds12-mutants.html %}</div>
  <figcaption>My first run. Seven bugs were caught; the weekday bug got past every test I had written.</figcaption>
</figure>

One bug survived. Shifting every weekday by one broke nothing, because every test took the
weekday as given. I added this, and the bug is now caught:

```python
def test_calendar_columns_mean_what_the_model_expects(raw_folder):
    """Monday is 0; night is 22:00 to 05:59."""
    at = pd.to_datetime(["2024-01-01 05:59", "2024-01-01 06:00", "2024-01-06 22:00"])  # Mon, Mon, Sat
    rows = [raw_row(tpep_pickup_datetime=t, tpep_dropoff_datetime=t + pd.Timedelta("9min")) for t in at]
    pd.DataFrame(rows).to_parquet(raw_folder / "yellow_tripdata_2024-01.parquet")
    out = data.build("2024-01").sort_values("pickup_at")
    assert out["dow"].tolist() == [0, 0, 5]
    assert out["is_weekend"].tolist() == [0, 0, 1]
    assert out["is_night"].tolist() == [1, 0, 1]
```

The model tests caught one bug in eight, for two reasons. The saved model was trained
before I broke the code, so a training bug can't show in it until the next retrain. And some
bugs barely move the average: turning route miles into kilometres on the way into the model
raises its MAE from 4.30 to 4.34, far under the 4.6 limit. A quality limit is a last
line of defence. The small tests find the bug, and they name it.

## Put CI on every pull request

[GitHub Actions](https://docs.github.com/en/actions) runs a **workflow**, a YAML file in
`.github/workflows/`, when something happens in the repository. A workflow has **jobs**, each
on its own fresh machine (a **runner**), and a job has **steps**: either a shell command (`run`)
or a published building block called an **action** (`uses`). Here is the project's
`ci.yml`:

{% raw %}
```yaml
name: ci

on:
  pull_request:
  push:
    branches: [main]
  schedule:
    - cron: "17 6 * * 1"   # Mondays, 06:17 UTC: the audit finds new problems in old code

permissions:
  contents: read           # nothing in this file needs more

concurrency:
  group: ci-${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: true # a newer push makes the older run pointless

jobs:
  test:
    runs-on: ubuntu-24.04
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - uses: actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0 # v7.1.0
        with:
          python-version: "3.13"
          cache: pip
          cache-dependency-path: requirements.txt
      - run: pip install --require-hashes -r requirements.txt
      - run: pip install --no-deps -e .
      - run: ruff check src service tests
      - run: ruff format --check src service tests
      - run: pytest -ra        # -ra lists every skipped test and why
```
{% endraw %}

I ran each command in a new virtual environment on a copy of the project without data, and
checked the file with [actionlint](https://github.com/rhysd/actionlint), which finds mistakes
in workflow files. The choices worth copying:

- **Pinned packages.** `requirements.txt` lists an exact version and a **hash** (a fingerprint
  of the file) for each package. Without pins, CI breaks on a day when you changed nothing. With
  `--require-hashes`, pip also refuses a file that isn't the one you pinned. The project itself
  isn't in that list, so it gets its own line.
- **Least permission.** The job gets a temporary GitHub token. `contents: read` lets it read
  the code and nothing else.
- **A timeout.** The default limit is
  [6 hours](https://docs.github.com/en/actions/reference/limits). A stuck test should cost
  you 15 minutes.
- **Lint first, tests after.** A **linter** (here [Ruff](https://docs.astral.sh/ruff/)) reads
  code without running it and finds unused names, likely bugs and untidy imports. It takes a
  second, so it fails first.

Then make it count: in the repository's settings, add a rule on `main` that requires the `test`
check to pass before merging. Until you do, CI is advice.

Keep this run under ten minutes. If it is slower, people stop waiting for it. Full training,
large data and long model tests belong in a nightly job or in the training pipeline.

### Catch the small things before the push

[pre-commit](https://pre-commit.com/) runs quick checks on your own machine at each commit, so
CI isn't spent on a stray space. The setup is in
[Part 2]({{ '/blog/2026/12/28/ds-pipeline-02-framing-and-setup/' | relative_url }}); a sensible
set is the linter, the formatter, a block on large files, and a scan for secrets. Anyone can
skip a local hook, so whatever matters must run in CI too.

### The same idea elsewhere

| Tool | Choose it when |
|---|---|
| [GitHub Actions](https://docs.github.com/en/actions) | The code is on GitHub |
| [GitLab CI/CD](https://docs.gitlab.com/ci/) | The code is on GitLab |
| [Azure Pipelines](https://learn.microsoft.com/en-us/azure/devops/pipelines/get-started/what-is-azure-pipelines) | The company lives in Azure DevOps |
| [AWS CodePipeline](https://docs.aws.amazon.com/codepipeline/latest/userguide/welcome.html) with [CodeBuild](https://docs.aws.amazon.com/codebuild/latest/userguide/welcome.html) | Everything must stay inside AWS |
| [Google Cloud Build](https://docs.cloud.google.com/build/docs/overview) | Everything must stay inside Google Cloud |

The words differ and the ideas don't: a trigger, steps on a clean machine, secrets, a gate. Use
the one that sits next to your code.

## Let the pipeline train

Continuous training chains the stages of this series: fetch data, check it, build features, train,
judge, register. You could put those in one script. A **pipeline orchestrator** gives you
more: it runs steps in order, retries the ones that fail, skips finished ones, runs on a
schedule and keeps a history of what happened. The steps form a **DAG** (directed acyclic
graph): a flow chart with no loops.

Here is the monthly retrain as an [Apache Airflow](https://airflow.apache.org/docs/apache-airflow/stable/index.html)
DAG. I haven't run this one here; it follows the Airflow 3 docs. The commands inside it
are the project's own.

{% include run-label.html run="no" %}

```python
from datetime import datetime, timedelta

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

STEPS = {
    "fetch": "python -m taxi.download",
    "clean": "python -m taxi.data",
    "check_data": "REQUIRE_DATA=1 pytest tests/test_data.py",
    "train": "python -m taxi.model",
    "check_model": "REQUIRE_DATA=1 pytest tests/test_model_quality.py",
    "gate": "python parts/part12_gate.py",      # exit code 1 stops everything after it
    "bundle": "python parts/part10_bundle.py",
}

with DAG(
    "taxi_duration_retrain",
    schedule="0 6 5 * *",            # 06:00 on the 5th of each month
    start_date=datetime(2024, 6, 1),
    catchup=False,                   # don't run every month since 2024 on day one
    max_active_runs=1,               # two retrains must never overlap
    default_args={"retries": 2, "retry_delay": timedelta(minutes=10)},
) as dag:
    tasks = [
        BashOperator(task_id=name, bash_command=cmd, cwd="/opt/taxi", append_env=True)
        for name, cmd in STEPS.items()
    ]
    for before, after in zip(tasks, tasks[1:]):
        before >> after
```

In a real system the list of months would come from the run's date instead of a constant in the
code, and each step would run in a container. Every step must also be **idempotent**: safe to run
twice with the same result, because retries will run it twice.

| Tool | What it is | Good fit |
|---|---|---|
| Cron, or a scheduled CI job | One command on a timer | One small model, minutes of training |
| [DVC pipelines](https://doc.dvc.org/user-guide/pipelines/defining-pipelines) | Stages in a file; reruns only what changed | One repository, one machine, reproducibility |
| [Airflow](https://airflow.apache.org/) | General scheduler, DAGs in Python | A data team already runs it |
| [Dagster](https://docs.dagster.io/), [Prefect](https://docs.prefect.io/) | Newer Python orchestrators; Dagster is built around the tables and models produced | A new project with no Airflow |
| [Metaflow](https://docs.metaflow.org/introduction/what-is-metaflow) | Python library for data science flows, laptop to cloud | Data scientists who don't want to run infrastructure |
| [Kubeflow Pipelines](https://www.kubeflow.org/docs/components/pipelines/overview/) | Containers as steps; the open source version runs on Kubernetes | You already have a Kubernetes platform team |
| [Amazon SageMaker Pipelines](https://docs.aws.amazon.com/sagemaker/latest/dg/pipelines.html) | Managed ML pipelines on AWS | Training already on SageMaker AI |
| [Agent Platform Pipelines](https://docs.cloud.google.com/gemini-enterprise-agent-platform/machine-learning/pipelines/introduction) | Managed runner for Kubeflow or TFX pipelines, in Gemini Enterprise Agent Platform (formerly Vertex AI) | Training already on Google Cloud |
| [Azure Machine Learning pipelines](https://learn.microsoft.com/en-us/azure/machine-learning/concept-ml-pipelines) | Managed ML pipelines on Azure | Training already on Azure ML |

Start at the top and move down when something hurts. Moving is cheap if each step is a plain
command that reads files and writes files. Keep logic out of the orchestrator.

## When to retrain

| Trigger | Works when | Watch out for |
|---|---|---|
| Schedule | Data arrives steadily; you want something simple and predictable | Retraining on nothing new; retraining on a broken month |
| Amount of new data | Volume is uneven | A burst from one source changes the mix |
| Performance drop | True answers arrive soon | By the time you see it, users have too |
| Drift alert | Answers arrive late | Inputs shift often without hurting the model, so expect false alarms |
| By hand | A known event: new prices, new product, new rules | It depends on someone remembering |

I would start with a schedule plus the by-hand button, and add a performance trigger once
[Part 13]({{ '/blog/2026/12/28/ds-pipeline-13-monitoring/' | relative_url }})'s monitoring is
in place. Let drift alerts call a person at first. A pipeline that retrains on every alert will
sooner or later retrain on corrupted data, and do it at night.

Pick the frequency by checking what a retrain buys. Adding April to the training months takes
the May error from 4.40 to 4.30. A tenth of a minute from one month is worth a monthly
job that costs almost nothing. It wouldn't justify a daily one. There is a floor too: the TLC, the
city agency that publishes these files, does so with
[about a two-month delay](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page), so
no schedule can make this model fresher than its data.

Automating *training* is a different decision from automating *promotion*. The first is safe
early: a new model that nobody serves harms nobody. The second needs a gate you trust.

## The gate: champion against challenger

The model in service is the **champion**; the new one is the **challenger**. The gate scores
both on the same recent, labelled trips that *neither* was trained on, and applies rules agreed
beforehand. Mine has three:

1. The challenger beats the lookup table by at least 15%.
2. It is not worse than the champion by more than 0.05 minutes, allowing for chance.
3. No group of trips gets more than 10% worse.

"Allowing for chance" needs an interval. The **bootstrap** gives one: draw a new test set
from the one you have, with replacement, 2,000 times; recompute the difference each time;
take the middle 95% of those 2,000 answers. Two choices decide whether the interval is honest.

Both models score the same trips, so work with the *difference* per trip. Most of the
trip-to-trip noise is shared, and it cancels.

And draw whole **days**, not single trips. May has 31 days. Each draw picks 31 days with
replacement, so some days appear twice and some not at all, and every trip of a chosen day
comes along. The code below keeps each day's total difference and trip count, and a draw's
mean is the picked totals divided by the picked counts.

```python
import numpy as np
import pandas as pd

from taxi.data import SEED, TEST, TRAIN, VALID, load
from taxi.model import FINAL_PARAMS, make_pipeline

MARGIN = 0.05  # minutes of MAE we would not notice


def fit(frame: pd.DataFrame, seed: int = SEED):
    m = make_pipeline(**FINAL_PARAMS).set_params(model__n_jobs=2, model__random_state=seed)
    return m.fit(frame, frame["duration_min"])


def interval_by_day(diff: pd.Series, day: pd.Series, times: int = 2000) -> np.ndarray:
    """95% interval for the mean of `diff`, resampling whole days."""
    rng = np.random.default_rng(SEED)
    g = diff.groupby(day).agg(["sum", "size"]).to_numpy()
    pick = rng.integers(0, len(g), (times, len(g)))
    means = g[pick, 0].sum(1) / g[pick, 1].sum(1)
    return np.quantile(means, [0.025, 0.975])


train, april, may = load(TRAIN), load(VALID), load(TEST)
champion = fit(train)
challenger = fit(pd.concat([train, april], ignore_index=True))

y = may["duration_min"]
diff = (y - challenger.predict(may)).abs() - (y - champion.predict(may)).abs()
low, high = interval_by_day(diff, may["pickup_at"].dt.date)
print(f"{diff.mean():+.3f} minutes, 95% interval {low:+.3f} to {high:+.3f}")
print("promote" if high < MARGIN else "keep the current model")
```

{% include run-label.html run="yes" %}

```text
-0.092 minutes, 95% interval -0.104 to -0.080
promote
```

Rule 2 passes because the top of the interval, -0.080, is below the +0.05 margin.

Days are the unit because trips on the same day share weather and traffic, so they are not
independent. By single trips the interval is -0.099 to -0.084, which claims more
certainty than 31 days of data can support. Even the day version is a little narrow: 31 is
few units to resample, and days in the same week are not fully independent either. Treat an
interval that only just clears the line as a "no". The same idea applies to customers with
many orders or patients with many visits: resample the customer.

One thing here is for show. May is this series' test month, kept back for the final
score, and the "April added" challenger is that final model. I reuse May because it is the
newest labelled month both models have never seen. A real gate can't keep doing that. Each
time a month decides which model ships, it has helped choose the model, and its score stops
being an unbiased estimate. In production each release is judged on the newest
month with true answers, which no earlier decision has touched.

The full script, `parts/part12_gate.py`, adds the other two rules and judges three challengers.

<figure class="sketch sketch--wide">
  {% include run-label.html run="yes" %}
  <div class="sketch-frame">{% include diagram-ds12-gate.html %}</div>
  <figcaption>Three challengers against the model trained on January to March, scored on 100,000 May trips.</figcaption>
</figure>

**April added** is the ordinary monthly retrain. Every group improves. Promote.

**Only a new seed** is the same data with different random numbers, a fair stand-in for a
change that does nothing. Its interval sits on zero. It passes my rules, because "not worse"
is all they ask. That is deliberate for a scheduled refresh, where newer data is a reason in itself.
For a new design, more features or a bigger model, I'd ask that the whole interval be below
zero. Extra complexity has to pay.

**April added, Brooklyn lost** is a data accident: trips starting in Brooklyn dropped out
before training. They were 4,066 of 400,000 rows, about 1%. The overall error rises
from 4.40 to 4.48, still under the 4.6 ceiling from the quality test, and trips from Manhattan and
Queens actually *improve* because April was added. But the error on Brooklyn trips more than
doubles, up 116%. A single threshold on the average would have shipped it. The comparison
and the slice rule both stop it.

Some details decide whether a gate works:

- **Take the baseline from the champion.** The lookup table lives inside each pipeline. If you
  use the challenger's own copy, a challenger trained on damaged data gets a damaged baseline
  and beats it easily.
- **Re-score the champion now.** Comparing with the number in last quarter's report
  compares two different months.
- **Use data newer than both training sets.** A champion that has already seen the test rows has
  an unfair advantage. The opposite mistake flatters the challenger.
- **Exit code 1 on "no".** That is how a script tells CI or an orchestrator to stop.
- **Freeze the rules.** Change a limit in its own pull request, never in the one that fails it.
- **Reusing a month wears it out.** Judge twenty challengers on the same May and one
  will win by luck, with a score it won't repeat. Move the gate's month forward with each
  release, and count how many challengers each month has judged.

The gate judges past data. It can't tell you how the new model behaves with live traffic, which
is what the canary is for.

## Ship with a way back

When a model passes the gate, CD takes over: build one image, deploy it without traffic, test
it, give it a little traffic, wait, then give it the rest. (An **image** is a packaged copy of
the service and everything it needs, from Part 10. A **canary** is a small share of real traffic
sent to the new version first, from Part 11.) Here are the important parts of a workflow for
Google Cloud Run. I haven't run this one here; it follows the
[GitHub](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-google-cloud-platform)
and [Cloud Run](https://docs.cloud.google.com/run/docs/rollouts-rollbacks-traffic-migration)
docs, and passes actionlint. The full file is `parts/part12_deploy.yml`.

{% include run-label.html run="no" text="from the docs, December 2026; the file passes actionlint" %}

{% raw %}
```yaml
name: deploy
on:
  workflow_dispatch:         # a button, with one input
    inputs:
      model_version:
        required: true

permissions:
  contents: read
concurrency:
  group: deploy-production   # one deployment at a time, and never cancel one half-way

env:
  REGION: us-central1
  SERVICE: taxi-duration
  IMAGE: us-central1-docker.pkg.dev/${{ vars.GCP_PROJECT }}/ml/taxi-duration

jobs:
  canary:
    runs-on: ubuntu-24.04
    environment: canary
    permissions:
      contents: read
      id-token: write        # lets this job ask GitHub for an OIDC token
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
      - id: auth
        uses: google-github-actions/auth@9f7340860df7cdfaba9f643d21e26ff0024a5e77 # v3.1.0
        with:
          workload_identity_provider: ${{ vars.GCP_WIF_PROVIDER }}
          service_account: ${{ vars.GCP_DEPLOYER }}
          token_format: access_token
      # ... set up gcloud, copy the approved model bundle from its bucket, log Docker in
      - id: build
        uses: docker/build-push-action@c3c9e263c25d99ce0380d002d59b67737d91b0dc # v7.4.0
        with:
          context: .
          push: true
          tags: ${{ env.IMAGE }}:${{ github.sha }}
      # ... get a second token ($TOKEN) that may call the private service
      - env:
          DIGEST: ${{ steps.build.outputs.digest }}
        run: |
          gcloud run deploy "$SERVICE" --image "$IMAGE@$DIGEST" --region "$REGION" \
            --port 8080 --no-traffic --tag candidate
          URL=$(gcloud run services describe "$SERVICE" --region "$REGION" --format json \
            | jq -r '.status.traffic[] | select(.tag == "candidate") | .url')
          curl --fail "$URL/ready" -H "Authorization: Bearer $TOKEN"
          gcloud run services update-traffic "$SERVICE" --region "$REGION" --to-tags candidate=5

  production:
    needs: canary
    runs-on: ubuntu-24.04
    environment: production  # waits here until a reviewer approves
    permissions:
      id-token: write
    steps:
      # ... sign in again
      - run: gcloud run services update-traffic "$SERVICE" --region "$REGION" --to-tags candidate=100
```
{% endraw %}

What each part is for:

**No stored cloud keys.** The old way was to paste a cloud key into GitHub's secrets. It never
expires, and if it leaks, whoever has it is you. With **OIDC** (OpenID Connect), GitHub gives
the job a signed note saying "this is repository X, on branch main". The cloud checks the
signature and your rules, then returns short-lived credentials. The same works on
[AWS](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-aws),
[Azure](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-azure)
and from [GitLab](https://docs.gitlab.com/ci/cloud_services/).

Your rules on the cloud side are the lock. Accept one repository and one branch, never "any
repository on GitHub". Copy the subject carefully: GitHub repositories created after 15 July
2026 put numeric owner and repository IDs in the token's subject
([format](https://docs.github.com/en/actions/reference/security/oidc)), so examples from
older tutorials won't match. When a job names an `environment`, as both jobs here do, the subject
carries the environment's name in place of the branch.

**Build once, promote the same thing.** The image is deployed by its **digest**, a fingerprint
of its contents. A tag such as `latest` can point to something else tomorrow. Don't rebuild
between the canary and production, or you will ship something you didn't test.

**An approval gate.** `environment: production` ties the job to a GitHub
[environment](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments),
where you list up to six reviewers; one must approve before the job starts. On the Free, Pro and
Team plans, required reviewers work only for public repositories. The approver should look at the
canary's errors and latency. If the answer is no, the canary keeps its 5% until you roll back, so
make that the first step of saying no.

**Rollback is one command.** The previous revision still exists, so going back means moving
traffic:

{% include run-label.html run="no" %}

```bash
gcloud run revisions list --service taxi-duration --region us-central1   # find the last good one
gcloud run services update-traffic taxi-duration --region us-central1 \
  --to-revisions taxi-duration-00041-abc=100                              # an example name
```

Write those lines in the runbook and practise it on an ordinary day. Because the model is inside
the image, code and model go back together.

### Dev, staging, production

Three environments are common. In **dev** you try things. **Staging** is a copy of production
where releases are rehearsed. **Production** is real. Keep them in separate cloud projects or
accounts, so a mistake in one can't touch another, and have them differ only in configuration.

ML adds one twist: a model trained in dev on a small sample says little about production. You
can promote the **model** (train once, move the file up) or promote the **code** (move the
training code up and train in each environment). Promoting the code is safer when only
production may see the full data. Promoting the model is simpler, and right for most
small teams. With one person and one model, a single project with a no-traffic candidate gives
you most of what staging does.

## Know exactly what is running

A service version used to be a Git commit. For a model it is a commit, *plus* the data,
*plus* the settings, *plus* the packages. **Lineage** is being able to walk back from any
prediction to all four. It takes a few fields saved at the right time:

| Record | How | Where |
|---|---|---|
| Code | Git commit hash | Model metadata, image tag |
| Data | Months used, row count, a hash of each file or a table snapshot ID | Model metadata |
| Settings | Hyperparameters and random seed | Experiment tracker, e.g. MLflow |
| Packages | Exact versions | Lock file, copied into the bundle |
| Result | Gate report: scores, interval, slices, who approved | Next to the model in the registry |
| In use | Model version in every response and log line | The service |

Part 10's bundle already stores most of these in `metadata.json`, and refuses to load if the
files or package versions don't match. For data that is too big to hash, use your lakehouse
table's snapshot ID, or [DVC](https://dvc.org/), which keeps a small pointer file in Git and the
data in a bucket. The test: pick last month's model and rebuild it from its record. If
you can't, the record is missing something.

## Infrastructure as code

You have probably clicked a service into existence in a cloud console. Nobody can review a
click, repeat it, or undo it a year later. **Infrastructure as code** (IaC) describes the
resources in files. A tool compares the files with reality, shows a plan, and makes the
changes. You review it like any other pull request.

This is the heart of what the deployment above needs, in Terraform. I haven't run this one
here; it follows the
[Google provider docs](https://registry.terraform.io/providers/hashicorp/google/latest/docs/resources/cloud_run_v2_service).
The full file is `parts/part12_main.tf`.

{% include run-label.html run="no" %}

```hcl
resource "google_service_account" "runtime" { # who the service runs as: no roles at all
  account_id = "taxi-duration-run"
}

resource "google_cloud_run_v2_service" "api" {
  name     = "taxi-duration"
  location = var.region

  template {
    service_account = google_service_account.runtime.email
    scaling {
      min_instance_count = 0
      max_instance_count = 5
    }
    containers {
      image = "us-docker.pkg.dev/cloudrun/container/hello" # a placeholder, for the first apply
    }
  }

  lifecycle { # the deploy workflow owns these; without this, `apply` would undo a release
    ignore_changes = [template[0].containers[0].image, traffic, client, client_version]
  }
}

resource "google_iam_workload_identity_pool_provider" "github" { # the OIDC lock
  workload_identity_pool_id          = google_iam_workload_identity_pool.github.workload_identity_pool_id
  workload_identity_pool_provider_id = "taxi-repo"
  attribute_mapping = {
    "google.subject"          = "assertion.sub"
    "attribute.repository_id" = "assertion.repository_id"
  }
  attribute_condition = "assertion.repository_id == '${var.repository_id}' && assertion.ref == 'refs/heads/main'"
  oidc { issuer_uri = "https://token.actions.githubusercontent.com" }
}
```

The `lifecycle` block draws a line many teams miss. Terraform owns what changes rarely: the
service, its identity, its permissions. The deploy workflow owns what changes with every
release: the image and the traffic. If both think they own the image, they will take turns
undoing each other.

`terraform plan` shows what would change and `terraform apply` does it. Terraform remembers
what it created in a **state** file, which can contain secrets: keep it in a private bucket
with locking, never in Git. Run `plan` in CI on each pull request and read it. The word to look
for is "destroy".

| Tool | You write | Note |
|---|---|---|
| [Terraform](https://developer.hashicorp.com/terraform) | HCL, its own language | Works with every major cloud; the most examples; its licence has not been open source since 2023 |
| [OpenTofu](https://opentofu.org/) | HCL | Open source fork of Terraform, hosted by the Linux Foundation |
| AWS [CloudFormation](https://docs.aws.amazon.com/cloudformation/) and [CDK](https://docs.aws.amazon.com/cdk/) | YAML or JSON; with the CDK, Python and others | AWS only; the CDK generates CloudFormation |
| [Bicep](https://learn.microsoft.com/en-us/azure/azure-resource-manager/bicep/overview) | Its own language | Azure only |
| [Pulumi](https://www.pulumi.com/docs/) | Python, Go and others | Every major cloud, in a language you know |

If your company already uses one, use that. HashiCorp's own way to write Terraform in Python,
CDK for Terraform, was
[deprecated and archived](https://github.com/hashicorp/terraform-cdk) in December 2025, so ignore
older tutorials that recommend it.

## Protect the pipeline itself

Your CI can read your code, publish images and deploy to production. That makes it a good
target. In March 2026, attackers moved the version tags of `trivy-action`, a widely used
security scanner, to point to code that
[stole credentials](https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23)
from the workflows that ran it. Those workflows asked for a version they trusted, and the name
had been moved.

- **Pin actions to a full commit hash**, with the version in a comment, as in the files above.
  A tag can move; a hash can't.
  [GitHub recommends it](https://docs.github.com/en/actions/reference/security/secure-use).
- **Let a bot keep the pins fresh.** Pins that never move collect old bugs.
  [Dependabot](https://docs.github.com/en/code-security/reference/supply-chain-security/dependabot-options-reference)
  opens the update as a pull request, and CI tests it. Set a `cooldown` of a few days, so
  you don't install a hijacked release in its first hours. Check that the bot understands your
  lock file: this project's comes from `uv pip compile`, and
  [uv's Dependabot guide](https://docs.astral.sh/uv/guides/integration/dependabot/) only promises
  support for a different file, `uv.lock`. So here the bot handles the actions, and the Python
  list is refreshed by rerunning that command.
- **Scan dependencies.** `pip-audit` compares your pinned versions with public vulnerability
  lists. Scan the image too.
- **Never put user text into a shell script.** A pull request title pasted straight into a `run:` step
  can carry a command. Pass it through `env:` and quote it.
- **Avoid `pull_request_target`** if you build or run a stranger's code. It runs with your
  repository's permissions.

```yaml
# .github/dependabot.yml
version: 2
updates:
  - package-ecosystem: github-actions
    directory: /
    schedule:
      interval: weekly
    cooldown:
      default-days: 7      # let others find a hijacked release first
```

I ran `pip-audit` on the packages that go into the service's image, and it found one problem:
[CVE-2026-92786](https://osv.dev/vulnerability/GHSA-fhjh-xqqj-cjf5) in LightGBM 4.7.0. A
specially made model file can write outside its memory when you compute SHAP values
(per-feature explanations of a prediction). As I write, 4.7.0 is the newest release and no fix is
listed. So read it and decide. This service loads only a model file we made, checked by its hash,
and never computes SHAP values. I accept the risk, in writing, with a date to look again:

```yaml
# CVE-2026-92786: a crafted LightGBM model file can write out of bounds during SHAP
# prediction. No fixed release yet. We only load model files we made, checked by hash.
# Look again by 2027-03-01.
- run: pip-audit --require-hashes --disable-pip -r service/requirements.txt --ignore-vuln CVE-2026-92786
```

A service that accepts model files from users would have to decide differently. The full list for
the whole series has two more affected packages. `pillow` has no fixed release yet. `setuptools`
is fixed in a newer version than this project's `setuptools<81` pin allows, so the fix means
lifting that pin and retesting. Neither is in the image, so I'd do that at the next update
instead of blocking a release: judge what ships first. The audit is
a separate job from the tests, and it also runs weekly, because new problems are found in old
packages. A finding shouldn't block someone's unrelated fix.

## How much of this do you need?

Google describes three levels of MLOps, and Microsoft's
[maturity model](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/mlops-maturity-model)
has five. They tell the same story with different rulers. Google's levels count what is
automated: nothing, then training, then the release of the training pipeline itself.
Microsoft's also grade people and process, and they split the manual stage in two: at its
level 1 the application around the model already has tests and automated builds, while the
model is still trained and handed over by hand.

| Level | What it looks like | Enough when |
|---|---|---|
| Google 0 (Microsoft 0 to 1): manual | Notebooks, a model handed over, a few releases a year | One model, low stakes, slow-moving world |
| Google 1 (Microsoft 2): automated training | A pipeline retrains, checks and registers | The model goes stale and retraining is routine |
| Google 2 (Microsoft 3 to 4): automated CI/CD | Pipeline code is tested and released automatically too | Several models or people, frequent changes |

The pairing is mine and approximate. A higher level isn't a better one. Each step costs time to
build and more to maintain. Going without has a cost as well, called **technical debt**: each
shortcut (a feature with no test, a deploy done by hand, a model nobody can rebuild) makes the
next change slower and riskier. Add the next piece when its absence has cost you something, in
roughly this order:

1. Code in Git, exact package versions, one command that trains.
2. Feature and data tests, run by CI on every pull request.
3. A gate script. Run it by hand at first.
4. Scripted deploy and a rehearsed rollback.
5. Scheduled retraining, with a person promoting.
6. Automatic promotion, once the gate has agreed with people many times in a row.

A batch model that scores a table every night needs steps 1 to 4 as much as an API does. "Deploy"
then means changing which model version the job loads.

## Which one when

| Situation | What I'd do |
|---|---|
| Alone, one model, a few updates a year | CI with tests; gate and deploy as scripts you run yourself |
| Small team, monthly retrain | The same, plus a scheduled pipeline and an approval step |
| Data team already runs Airflow | Put training there; don't add a second orchestrator |
| All in one cloud, many models | That cloud's ML pipelines and registry |
| Regulated decisions | Everything above, with a named approver, stored gate reports and no automatic promotion |
| True answers take months | Schedule plus drift alerts for a person; promote with a shadow run (new model scores live traffic, answers unused) |
| Very small test set | Wide intervals: ask for a clear win, or don't switch |
| Deep learning on GPUs | CI trains for a few steps on a tiny batch to prove the code runs; full training goes in the pipeline |

## Mistakes I'd watch for

1. **Testing only the API.** All requests return 200 while the features are wrong. Write the
   feature tests first.
2. **Letting skips hide.** Print them, and run the full suite with `REQUIRE_DATA=1` somewhere.
3. **Exact numbers in model tests.** `assert mae == 4.303` fails on a different processor. Use
   limits and tolerances.
4. **Promoting on the average alone.** One lost borough moved the average by 0.09 minutes and
   doubled its own error.
5. **Retraining on bad data.** Check the batch before training. A model trained on a broken month
   can still look fine overall.
6. **Rebuilding between staging and production.** Move the same digest along.
7. **Two owners for one setting.** Decide what Terraform manages and what the deploy script
   manages.
8. **Having no practised rollback.** The first try shouldn't be during an incident.

## Checklist

- Every change goes through a pull request, and CI must pass before merging.
- CI passes on a clean clone with no private data, in under ten minutes.
- The cleaning rules are tested with one bad row each.
- A schema checks every new batch, and is itself tested on bad data.
- There is a leakage test, and a single-row-equals-batch test.
- Features built by the service are compared with features built in training.
- The model is tested against a baseline, by slice, and for direction and invariance.
- You have broken the code on purpose and seen a test fail.
- The gate compares with the current model on data new to both, with an interval.
- Code, data, settings, packages and gate report are recorded for each model.
- The image is built once and deployed by digest.
- CI signs in to the cloud with OIDC and holds no permanent keys.
- Actions are pinned to commit hashes, and a bot updates them.
- Rollback is one command, written down and rehearsed.

## Go deeper

- [The ML Test Score](https://research.google/pubs/the-ml-test-score-a-rubric-for-ml-production-readiness-and-technical-debt-reduction/):
  28 tests from Google engineers, with a scoring sheet for your own system.
- [Rules of Machine Learning](https://developers.google.com/machine-learning/guides/rules-of-ml):
  43 short rules; the ones on training/serving skew fit this part best.
- [Continuous Delivery for Machine Learning](https://martinfowler.com/articles/cd4ml.html): a long
  worked example of the whole loop, on Martin Fowler's site.
- [Testing Machine Learning Systems](https://madewithml.com/courses/mlops/testing/): a hands-on
  lesson on code, data and model tests.
- [OWASP Top 10 CI/CD Security Risks](https://owasp.org/www-project-top-10-ci-cd-security-risks/):
  how pipelines get attacked, and what stops it.
- [ML Atlas: MLOps & Deployment](https://yaksh-patel.github.io/ml-guide/#mlops) and
  [ML Atlas: A/B Testing](https://yaksh-patel.github.io/ml-guide/#abtest): my study notes on the
  wider picture, and on comparing two versions with live traffic.

The next part is about what happens after release: watching the model, noticing when it
drifts, and deciding when to press the retrain button.
