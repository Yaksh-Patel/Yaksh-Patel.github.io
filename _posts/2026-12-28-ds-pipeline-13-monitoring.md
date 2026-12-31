---
title: "Part 13: Monitoring, logging and knowing when to retrain"
date: 2026-12-28
categories: [ml-systems]
tags: [data-science-pipeline, monitoring, drift, mlops]
series: ds-pipeline
part: 13
series_child: true
read_time: 37
math: true
excerpt: "What to log, how to measure drift, and what fourteen real weeks did to the taxi model. Then the whole series as one checklist."
---

This is the last stage of the pipeline, and the only one that never finishes. Coming in,
you have a model that is packaged, deployed and released through an automated gate
(Parts [10]({{ '/blog/2026/12/28/ds-pipeline-10-packaging/' | relative_url }}),
[11]({{ '/blog/2026/12/28/ds-pipeline-11-cloud-deployment/' | relative_url }}) and
[12]({{ '/blog/2026/12/28/ds-pipeline-12-cicd/' | relative_url }})). Going out, you have a
record of every prediction, a few alerts that mean something, and a tested answer to
"should we retrain?". I run all of it on the taxi model, using months it was not trained on:
May and June 2024, and January 2025, when New York started charging vehicles to enter
central Manhattan. If you took Part 7 or 8, [this section says what changes for you](#if-you-came-from-the-classification-or-unsupervised-track).
The post ends with one checklist for all thirteen parts.

<aside class="in-short" aria-label="In short" markdown="1">

**In short** (the shipped model on months it never saw)

- The drift score stayed near zero, 0.035 at most, so every input looked stable. [What the taxi data says](#what-the-taxi-data-says)
- Yet in May trips ran 2.13 minutes longer than predicted. Watching inputs alone would have missed it. [How the model really did](#how-the-model-really-did)
- January 2025 had the best MAE, 3.44 minutes, and the lowest skill: it removed only 17.9% of the error left by the route's usual time. [How the model really did](#how-the-model-really-did)
- A classifier's AUC held at about 0.85 while the precision of its flags fell from 62% to 35%. [Classifiers](#if-you-came-from-the-classification-or-unsupervised-track)
- An alert on p-values fired in 14 of 14 weeks. [Alerts someone will act on](#alerts-someone-will-act-on)
- Retraining helped in June 2024 and hurt in January 2025. [When to retrain](#when-to-retrain-and-on-what)

</aside>

<details class="toc" markdown="1">
<summary>On this page</summary>

* toc
{:toc}

</details>

## Four layers to watch

Ordinary software fails loudly. A function raises an error, a page stops loading, somebody
gets paged. A model fails quietly: it accepts strange inputs, returns a number of the right
type in ten milliseconds, and the number is wrong. Nothing in the web server knows that.

So monitoring a model means watching four things, and each one answers a different question.

| Layer | Question | Examples |
|---|---|---|
| Service | Is it up and fast? | latency, error rate, traffic, memory |
| Data | Do the inputs look like the training data? | missing values, unknown categories, shifted distributions |
| Model | Are the answers still right? | error, bias, calibration, by segment |
| Business | Is anybody better off? | bookings kept, complaints, cost per decision |

The first two need no true outcome. The last two do, and the business layer needs patience as well.

The layers differ in *when* they can speak, and that shapes everything else.

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds13-layers.html %}</div>
  <figcaption>The signals that arrive first prove least. You need the early ones for speed and the late ones for truth.</figcaption>
</figure>

If you can build only one of the last three, build the model layer: it tells you whether the thing
works. The data layer warns you while you wait, and explains the model layer once it moves.

## What to log

A **log** is a timestamped record of one event. The habit to break is writing logs as
sentences for people. Write them as **structured logs** instead: one JSON object per line,
with the same field names every time, so that a machine can filter and count them.

```python
import json, logging
from datetime import UTC, datetime

class JsonFormatter(logging.Formatter):
    def format(self, record):
        line = {
            "ts": datetime.fromtimestamp(record.created, UTC).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "event": record.getMessage(),
            **getattr(record, "fields", {}),
        }
        if record.exc_info:
            line["error"] = self.formatException(record.exc_info)
        return json.dumps(line, default=str)

log = logging.getLogger("taxi.service")
log.setLevel(logging.INFO)
handler = logging.StreamHandler()          # in a container, the platform collects this stream
handler.setFormatter(JsonFormatter())
log.addHandler(handler)
```

A line from my run looks like this:

```json
{"ts": "2026-12-28T08:17:47.034+00:00", "level": "INFO", "event": "predict", "request_id": "41939abe-2284-4bf8-811a-f419d76a081f", "model": "duration-2024-04", "status": "ok", "latency_ms": 51.3}
```

Two fields do most of the work. The **request id** is a unique string that travels with one
request through every service it touches, so you can pull one customer's bad afternoon out of
a million lines. The **model version** lets you say "this started with the release on
Tuesday". Without it, every investigation starts with guesswork.

### The prediction record

Service logs answer "what happened to this request?". To judge the model you need a second,
more careful record: one row per prediction, in a table you will keep.

| Field | Why you will want it |
|---|---|
| `request_id` | links the row to the service logs |
| the entity's own key (`trip_id`) | the only way to join the outcome later |
| time of prediction, in UTC | windows, delays, replays |
| model version | comparing releases, rollback |
| the features **as the model saw them** | drift, debugging, retraining without skew |
| the raw prediction, and the score before any threshold | calibration, trying other thresholds |
| the action taken, and why | a rule or a person may have overruled the model |
| fallbacks used | "the model was down and we served the route median" is not a prediction |

Log the features at the moment of prediction. Recomputing them next month from the
warehouse gives you next month's version of the past, with late-arriving rows and corrected
values included. A gap between the features used in training and those seen in production is
called **training/serving skew**
([Part 5]({{ '/blog/2026/12/28/ds-pipeline-05-features/' | relative_url }}) covers where it comes from).

### What not to log

A zone, a minute and a customer id add up to somebody's location history. Log the least that
does the job: a pseudonymous key instead of a name or phone number, no free text you haven't
screened, and never passwords, tokens or card numbers. Decide who can read the
table and when rows are deleted.

As a starting point, I'd keep raw service logs for one to
three months, and the prediction table for at least a year plus the time outcomes take to
arrive, because comparing with the same season last year turns out to matter a great deal.
If the law or your customers can ask for deletion, the key has to make deletion possible.

Volume is rarely a problem at this scale. The line above is 195 bytes. At 3.5 million trips a
month, about the size of the real taxi files, that is about 0.7 GB before compression. If you serve
billions, sample the successful requests and keep every error.

## Joining predictions to the truth

The **prediction store** is that table, plus a second one for outcomes. For the taxi
model an outcome is a finished trip. In the companion project I used SQLite to keep it small;
a warehouse table works the same way.

```sql
SELECT p.model_version,
       count(*)                                     AS predictions,
       count(o.trip_id)                             AS labelled,
       avg(abs(o.duration_min - p.predicted_min))   AS mae,
       avg(o.duration_min - p.predicted_min)        AS bias
FROM predictions p
LEFT JOIN outcomes o USING (trip_id)
GROUP BY 1;
```

I sent 1,000 June 2024 trips through a small service and delivered outcomes for half of them.
The query returned 1,000 predictions, 500 labelled, a mean absolute error (MAE: the average
size of a miss) of 4.36 minutes, and a **bias** (the average *signed* miss, actual minus
predicted) of +2.10 minutes. Use a `LEFT JOIN`, and report the labelled share every time. An
error measured on the 30% of rows that happened to get labels is a different number from the
one you wanted.

Two traps live in this join:

- **The first labels are not typical.** Look at trips picked up in the last twenty minutes, and
  the only finished ones are short. Error computed on them will look wonderful. Wait until
  the longest reasonable outcome has had time to arrive (three hours covers this data, which is
  cut at 180 minutes), and only then score that window.
- **The model can choose its own labels.** If a model declines a transaction, you never find out
  whether it was fraud. Your labels now come only from cases the model liked. Keep a small random
  sample that goes through regardless, where that is safe and fair, or your measurements will
  slowly stop describing reality.

## Metrics, logs and traces

Logs are one of three kinds of telemetry.

- A **log** is one event with its details.
- A **metric** is a number over time, already added up: requests per second, errors per
  minute. Cheap to store and fast to query, so alerts and dashboards run on metrics.
- A **trace** follows one request across services and shows where the time went: say 3 ms in the
  gateway, 40 ms fetching features, 6 ms in the model.

[Prometheus](https://prometheus.github.io/client_python/) is the common open-source choice for
metrics: your service exposes a `/metrics` page, and Prometheus reads it every few seconds.
[Grafana](https://grafana.com/docs/grafana/latest/) draws the charts.
[OpenTelemetry](https://opentelemetry.io/docs/concepts/signals/) is the vendor-neutral
standard for producing all three, so that you can change where they are sent without touching
the application code.

Here is the taxi endpoint with metrics added. The full version, with the prediction store, is
in the [companion project](https://github.com/Yaksh-Patel/ds-pipeline-nyc-taxi) as
`parts/part13_service.py`. A production service would also validate its inputs, as in
[Part 10]({{ '/blog/2026/12/28/ds-pipeline-10-packaging/' | relative_url }}).

```python
import time, uuid
import joblib, pandas as pd
from fastapi import FastAPI, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from taxi.data import AT_PICKUP, ROOT

VERSION = "duration-2024-04"
REQUESTS = Counter("predict_requests_total", "Prediction requests", ["status"])
LATENCY = Histogram("predict_latency_seconds", "Time spent answering /predict",
                    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5))
PREDICTED = Histogram("predicted_minutes", "What the model is saying",
                      buckets=(5, 10, 15, 20, 30, 45, 60, 90))
MISSING = Counter("feature_missing_total", "Missing inputs", ["feature"])

model = joblib.load(ROOT / "artifacts/duration_model.joblib")
app = FastAPI()

@app.post("/predict")
def predict(trip: dict, request: Request):
    request_id = request.headers.get("x-request-id", str(uuid.uuid4()))
    start, status = time.perf_counter(), "error"
    try:
        x = {c: trip.get(c) for c in AT_PICKUP}
        for c, v in x.items():
            if v is None:
                MISSING.labels(c).inc()
        row = pd.DataFrame([x]).astype({"passenger_count": "float64"})
        minutes = float(model.predict(row)[0])
        PREDICTED.observe(minutes)
        status = "ok"
        return {"request_id": request_id, "minutes": round(minutes, 1), "model": VERSION}
    finally:
        took = time.perf_counter() - start
        LATENCY.observe(took)
        REQUESTS.labels(status).inc()
        log.info("predict", extra={"fields": {"request_id": request_id, "model": VERSION,
                                              "status": status, "latency_ms": round(1000 * took, 1)}})

@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
```

After those 1,000 requests and one deliberately broken one, the page included:

```text
predict_requests_total{status="ok"} 1000.0
predict_requests_total{status="error"} 1.0
feature_missing_total{feature="passenger_count"} 117.0
predicted_minutes_bucket{le="15.0"} 635.0
```

The last two are about the model, and they cost a few lines each. If `feature_missing_total` jumps, an
upstream field has gone. If `predicted_minutes` collapses into one bucket, the model is
returning nearly the same answer for everyone. You know within minutes, long before any outcome
arrives.

Three practical points. Never use a request id, customer or free text as a metric **label**: each
distinct value creates a new time series, and Prometheus will drown. Those belong in logs. If
you run several worker processes, each has its own counters, and the Python client needs its
[multiprocess mode](https://prometheus.github.io/client_python/multiprocess/). And keep
`/metrics` on an internal network.

### Percentiles, and a promise about them

Don't rely on average latency. The **95th percentile** (p95) is the time that 95% of
requests beat, and it describes the slow experience that an average hides. On my laptop,
calling the app in-process, the 1,000 requests gave a median of 9 ms, a p95 of 15 ms and a p99 of
19 ms. A real network adds to all three.

You can't average percentiles across servers. That is why the code records a histogram: bucket counts
can be added across machines, and the percentile is estimated from the total.

{% include run-label.html run="no" %}

```text
histogram_quantile(0.95, sum by (le) (rate(predict_latency_seconds_bucket[5m])))
```

The estimate can only be as fine as the buckets, so put one bucket edge exactly at the limit you care
about. (I haven't run a Prometheus server here; the query follows the
[Prometheus histogram docs](https://prometheus.io/docs/practices/histograms/).)

A **service level objective** (SLO) turns this into a promise: "99.5% of requests succeed
within 100 ms, over 30 days". The remaining 0.5% is the **error budget**, equal to 3.6 hours of
total outage. Alert on how fast the budget is burning, not on each blip. Google's
[SRE workbook](https://sre.google/workbook/alerting-on-slos/) suggests paging someone when 2% of a month's
budget goes in one hour.

### The same thing on each cloud

{% include run-label.html run="no" %}

| Cloud | Logs, metrics and alerts | Traces |
|---|---|---|
| AWS | [CloudWatch](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/WhatIsCloudWatch.html): Logs, metrics, alarms | [X-Ray](https://docs.aws.amazon.com/xray/latest/devguide/aws-xray.html) |
| Google Cloud | [Cloud Logging](https://docs.cloud.google.com/logging/docs) and [Cloud Monitoring](https://docs.cloud.google.com/monitoring/docs) | [Cloud Trace](https://docs.cloud.google.com/trace/docs) |
| Azure | [Azure Monitor](https://learn.microsoft.com/en-us/azure/azure-monitor/fundamentals/overview): Logs, metrics, alerts | [Application Insights](https://learn.microsoft.com/en-us/azure/azure-monitor/app/app-insights-overview) |

I haven't run any of the cloud services, Grafana or an OpenTelemetry collector here; the table and
the notes around it follow their docs. Use OpenTelemetry to produce the traces. AWS itself put the older X-Ray SDKs into
[maintenance mode](https://docs.aws.amazon.com/xray/latest/devguide/xray-sdk-daemon-timeline.html) in February 2026
and recommends it. For logs, managed containers usually collect whatever you print, so the JSON formatter
above is often all you need on day one.

## Three kinds of drift

**Drift** means the world has moved since training. Write the training data as a joint
distribution of inputs $$x$$ and outcome $$y$$. It splits two ways:

$$
P(x, y) = P(y \mid x)\, P(x) = P(x \mid y)\, P(y)
$$

Each piece can move, and they have different names, symptoms and cures.

| Kind, and what moves | Taxi example | Usual cure |
|---|---|---|
| **Covariate drift** (data drift): $$P(x)$$ | more trips start at the airport | often nothing; retrain if the new region was thin in training |
| **Label drift** (prior shift, a change in base rate): $$P(y)$$ | fewer trips run late | recalibrate, revisit the threshold |
| **Concept drift**: $$P(y \mid x)$$ | the same route at the same hour takes longer | retrain on newer data, or add the missing feature |

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds13-drift.html %}</div>
  <figcaption>The bars are measured on the taxi data; the curves are drawn to show the idea.</figcaption>
</figure>

The names overlap in practice. If $$P(y \mid x)$$ changes, $$P(y)$$ usually changes with it. What matters is that
covariate drift is visible in the inputs alone and concept drift is not. If the inputs stay put and only the link moves, no amount of
input monitoring can see it. The taxi data is about to show exactly that.

Drift also has a shape. It can be sudden (a new law, a broken sensor), gradual (habits
change), or **seasonal**, meaning it comes back every year. Seasonal drift is easy to
mistake for the other two.

## Measuring drift

Every method compares two samples: a **reference** (the training data, or a stable past period)
and a **current window** (last day, last week).

**Population stability index (PSI).** Cut the reference into bins, usually ten with equal
counts. With $$r_i$$ and $$c_i$$ the shares of reference and current rows in bin $$i$$:

$$
\text{PSI} = \sum_{i=1}^{B} (c_i - r_i) \ln \frac{c_i}{r_i}
$$

**Kolmogorov–Smirnov (KS).** The largest vertical gap between the two cumulative distribution
functions, from 0 to 1: $$D = \max_x \lvert F_r(x) - F_c(x) \rvert$$. It comes with a p-value.

**Wasserstein distance** (earth mover's). The least average distance you would have to move values to turn
one distribution into the other: $$W = \int \lvert F_r(x) - F_c(x) \rvert \, dx$$. It is in the feature's own units, so
"trip times moved by 1.7 minutes" (May, measured this way) means something to a colleague. Divide by the reference standard deviation to
compare features.

**Jensen–Shannon (JS) distance.** With $$m = \tfrac{1}{2}(r + c)$$ the average of the two
binned distributions and KL the Kullback–Leibler divergence,
$$\text{JS} = \sqrt{\tfrac{1}{2}\text{KL}(r \Vert m) + \tfrac{1}{2}\text{KL}(c \Vert m)}$$. With base-2
logs it stays between 0 and 1, and unlike PSI it survives empty bins. Some tools report the
divergence, without the square root, so check before copying a threshold.

**Chi-square.** For categories: compares observed counts with those expected if the two samples shared the
same mix. Its effect size is Cramér's V, which also runs from 0 to 1.

PSI is short enough to write yourself, and doing so forces the decisions that matter: where the bins come
from, what to do with missing values, and what to do with an empty bin.

```python
import numpy as np
import pandas as pd

def psi(ref, cur, bins=10, eps=1e-4):
    """Numeric PSI. Bins come from the reference; missing values get their own bin."""
    ref, cur = pd.Series(ref), pd.Series(cur)
    edges = np.unique(np.nanquantile(ref, np.linspace(0, 1, bins + 1)))
    edges[0], edges[-1] = -np.inf, np.inf
    r = pd.cut(ref, edges).value_counts(normalize=True, dropna=False, sort=False)
    c = pd.cut(cur, edges).value_counts(normalize=True, dropna=False, sort=False)
    r, c = r.align(c, fill_value=0)
    r, c = r.clip(lower=eps), c.clip(lower=eps)      # an empty bin would give log(0)
    return float(((c - r) * np.log(c / r)).sum())
```

### What the taxi data says

The reference is January to April 2024, which is what the shipped model was trained on. Each month
is a sample of 100,000 cleaned trips.

{% include run-label.html run="yes" %}

| PSI against the reference | May 2024 | June 2024 | Jan 2025 |
|---|---|---|---|
| route's usual minutes | 0.001 | 0.002 | 0.001 |
| passenger count | 0.012 | 0.016 | 0.035 |
| pickup zone | 0.006 | 0.011 | 0.012 |
| predicted minutes | 0.002 | 0.001 | 0.000 |
| actual minutes | 0.015 | 0.008 | 0.009 |

The first three rows are inputs (a missing passenger count is its own category), the fourth is the
model's output, and the last is the outcome.

The usual rule says below 0.1 is stable, 0.1 to 0.25 deserves a look, and above 0.25 is a real
shift. By that rule nothing has happened here, in any month, to anything.

### Where 0.1 and 0.25 come from

They are a convention from credit scoring, not a statistical result. A
[critical review of PSI](https://arxiv.org/abs/2303.01227) points out that they ignore both sample size and
the number of bins. If nothing has changed at all, PSI is still above zero, on average roughly

$$
(B - 1)\left(\frac{1}{n_{\text{ref}}} + \frac{1}{n_{\text{cur}}}\right)
$$

I checked by drawing samples from the reference itself. With 100 rows the average PSI was 0.092, which is
nearly an alarm caused by nothing. With 1,000 rows it was 0.009, and with 10,000 it was 0.001. More bins raise the score too:
January's predictions go from 0.0004 with 5 bins to 0.0036 with 200.

So set thresholds from your own history. Score each ordinary week of the reference period against the whole of
it, and keep the largest value you get. For the 17 weeks of January to April 2024:

| PSI | Worst ordinary week | Highest live month |
|---|---|---|
| route's usual minutes | 0.004 | 0.002 |
| passenger count | 0.014 | 0.035 |
| pickup zone | 0.022 | 0.012 |
| predicted minutes | 0.003 | 0.002 |
| actual minutes | 0.009 | 0.015 |

That changes the reading. Missing passenger counts in January 2025, at 0.035, are about two and a half times
worse than any ordinary week, although 0.035 is "stable" by the textbook. The blank share really did go from
7.9% to 12.9%. Actual minutes in May also stand out. A week is a smaller sample than a month, so by the formula
above its PSI runs higher from noise alone. That makes this bar a strict one for monthly figures, and those two
are over it anyway.

### Why p-values fail here

A p-value answers "could this difference be chance?". With enough rows the answer is nearly always no, because no
two months are ever exactly the same. I compared the route's usual minutes in the reference and in May at different sample
sizes, taking the median of 20 draws:

| Rows per side | KS statistic | p-value |
|---|---|---|
| 500 | 0.053 | 0.49 |
| 5,000 | 0.024 | 0.11 |
| 50,000 | 0.016 | 0.000002 |
| 100,000 | 0.016 | 0.00000000002 |

Every row compares the same two populations. Only the sample grew. (The statistic itself is noisy and
too high in small samples, which is why it settles as you go down.) A rule of "alert if p < 0.05" is a
row counter. At production volume, alert on the **size** of the change (PSI, KS statistic, Wasserstein)
and use p-values only for small windows.

### One classifier to compare everything

The tests above look at one column at a time and miss changes in how columns combine. A **domain classifier** does not:
label reference rows 0 and current rows 1, train a model to tell them apart, and read its cross-validated
AUC, the chance it ranks a random current row above a random reference row. 0.5 means it can't tell the
periods apart.

On the raw pickup columns it scored 0.54 for May, 0.54 for June and 0.56 for January 2025.
Without passenger count and vendor, January drops to 0.53. The inputs hardly moved, and about half of what
little movement there was came from those two fields. Leave timestamps and row ids out, or it will separate the periods perfectly and
tell you nothing.

| Method, and the data it takes | Reach for it when | Watch out for |
|---|---|---|
| PSI: binned numbers, categories | you want one familiar score per feature | bins, small samples, empty bins |
| KS statistic: numbers | you want no bins to choose | weak in the tails; ignore p at scale |
| Wasserstein: numbers | you want an answer in real units | outliers pull it; scale before comparing |
| JS distance: binned numbers, categories | you want a bounded score | needs bins for numbers |
| Chi-square, Cramér's V: categories | small windows; V for size | rare categories |
| Domain classifier: whole tables, embeddings | many features, joint changes | slower; leaks through time columns |

For text and images, run these on **embeddings** (the numeric vectors a model produces from them) or on simple facts:
length, language, brightness, share of unknown words.

## How the model really did

Now the outcomes. The model being watched is the one that shipped: the final settings from
[Part 9]({{ '/blog/2026/12/28/ds-pipeline-09-tuning-final-model/' | relative_url }}), refitted on training plus
validation, so on January to April 2024. That is why its May MAE is 4.30 here, where earlier parts quote 4.40
for the same settings trained on January to March. The baseline is the route's median time from the same four
months, which is why it reads 5.50 and not the 5.59 of earlier parts. **Skill** is the share of the baseline's
error that the model removes: $$1 - \text{MAE}_{\text{model}} / \text{MAE}_{\text{route median}}$$.

{% include run-label.html run="yes" %}

| | May 2024 | June 2024 | Jan 2025 |
|---|---|---|---|
| average trip, minutes | 17.5 | 17.0 | 14.7 |
| MAE, minutes | 4.30 | 4.17 | 3.44 |
| bias, minutes | +2.13 | +1.81 | −0.13 |
| baseline MAE, minutes | 5.50 | 5.22 | 4.19 |
| skill | 21.7% | 20.0% | 17.9% |

Bias is actual minus predicted, as before: a plus means trips took longer than the model said.

Read the May column again next to the drift table. The inputs had barely moved, and trips
ran over two minutes longer than predicted on average. The same routes at the same hours had become slower. That is
concept drift, and the input monitor had nothing to say about it.

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds13-weeks.html %}</div>
  <figcaption>The same fourteen weeks seen by two monitors. The inputs were route minutes, route miles and hour of day.</figcaption>
</figure>

Some of that bias is by design. The model is trained to minimise absolute error, so it predicts a middle value (the median), and a few very long
trips pull the average above it. That accounts for a steady plus in the bias, not for one that comes and goes with the calendar.

And it was moving before the model shipped. On its own four training months the bias was +0.19 in
January, +0.58 in February, +1.02 in March and +1.24 in April. Those figures are in-sample, so they flatter
the model, but the direction is plain: trips slowed through the spring, and the model has no
input for the time of year. May's +2.13 is the next step of that climb, about 0.9 minutes beyond
April. A chart of bias by training month would have warned of it before launch.

Then look at January 2025. Nine months after its last training data, the model has its *best* MAE of the three.
But trips were shorter, and short trips are easier to predict in minutes. The baseline improved as well, and skill was the
lowest of the three. **Always track error next to the error of a simple baseline**, or you will praise and blame the model for the
season.

Weeks show what months hide. The week of 30 December, cut to 1–5 January, had a skill of just 10%, about half
the usual level. Those are holiday streets, and nothing in the features says "holiday". That points to a missing
feature more than to a model going stale.

## Season, congestion pricing and our own cleaning

On 5 January 2025, New York began charging vehicles
to enter Manhattan at or below 60th Street, and a per-trip
charge appeared in the taxi files as a new column, `cbd_congestion_fee`
(the [TLC data dictionary](https://www.nyc.gov/assets/tlc/downloads/pdf/data_dictionary_trip_records_yellow.pdf) gives the date). The bias moved from
about +2 minutes in June to about zero in January. Before crediting the city, rule out yourself.

### First, the cleaning

Our rule "keep only fares above zero" was written for 2024, when a negative fare usually meant a refund. By January
2025 it was also removing about 71,000 trips that had a negative fare but a positive total, and looked like real rides
([Part 3]({{ '/blog/2026/12/28/ds-pipeline-03-raw-data/' | relative_url }}) found them). That is 2.2% of that
month's otherwise valid trips, against 0.1% a year earlier. A new vendor's 1,206 trips vanished as well, because their pickup and drop-off times are
identical, so they have no duration to check. The rule didn't change. The data did, so the same rule kept a different population.

So I put the negative-fare trips back and scored January 2025 again:

| January 2025 | Cleaned as before | Trips put back | Removed trips only |
|---|---|---|---|
| MAE, minutes | 3.42 | 3.42 | 3.22 |
| bias, minutes | −0.11 | −0.11 | −0.23 |
| skill | 18.2% | 18.3% | 20.6% |
| passenger count missing | 12.5% | 14.4% | 99.7% |

(These are fresh samples of the month, so the first column differs slightly from the table above.)

The verdict on the model survives. The verdict on the data does not quite: almost all the removed trips have no passenger count,
so the cleaning was hiding part of the drift measured above. **Count the rows each rule removes, every run, and alert on that too.**

### Then the season

"Before and after 5 January" can't separate the charge from the season, because "before" is four days of New Year. "January against June" can't
either. The fairest comparison I have is the same three full weeks of January in
2024 and 2025 (8 to 28 January and 6 to 26 January), on the full raw files, with the mix of routes held at its
2024 level. The files don't say which taxi zones are inside the charging area, so I took the 37 zones where
most trips that start and end in the same zone carry the new fee. Trips
that never touched the zone show what else changed between the years.

| Trips, by where they start and end | Minutes, Jan 2024 | Minutes, Jan 2025 | Change |
|---|---|---|---|
| both ends inside the zone | 11.3 | 10.8 | −4.4% |
| one end inside | 19.7 | 18.8 | −4.4% |
| neither end inside | 13.0 | 13.1 | +0.7% |

Trips touching the zone got about 4% quicker, and the others did not. Putting the negative-fare trips back moves none of
these by more than 0.1 points. That is what a real effect of the charge would look like. It isn't proof of one:
weather, roadworks and anything else that changed in Manhattan alone would look the same, and I have only one January on each side.
([ML Atlas: Causal Inference](https://yaksh-patel.github.io/ml-guide/#causal) covers this kind of
comparison, difference-in-differences, and what it assumes.)

For the model, the useful question is how much of the change was season. I trained a model on February to April 2024 only, so it had seen neither January,
and scored it on both. Its MAE was 3.56 in January 2024 and 3.53 in January 2025, and its skill 18.5% and 17.4%.
The two Januaries were nearly the same to it.

Split by area, over the same three weeks, its bias on trips inside the zone went from +0.05
to −0.55 minutes, while outside it went from +0.38 to +0.33. So two changes were mixed together: a large seasonal one that
came back, and a smaller new one in the part of the city where the charge applies. **The overall number showed only the first. The segment view found the second.**

## When the truth is late or missing

A taxi trip labels itself within the hour. A loan can take a year, and some decisions never get a label.
You have three ways to cope.

**Proxies.** Find something earlier that moves with the outcome: how often users correct a suggestion, how
often staff overrule it, complaints, refunds, or a missed first payment in place of a year's default. Check on past data that the proxy did move
with the outcome.

**A labelled sample.** Send a small random sample each week to people who label it. I'd take two hundred random rows
over twenty thousand convenient ones.

**Performance estimation.** You can estimate the error before labels exist. Two ideas,
both implemented in [NannyML](https://nannyml.readthedocs.io/en/stable/how_it_works/performance_estimation.html):

- *Confidence-based performance estimation* (CBPE), for classifiers. If the probabilities are calibrated, a prediction of 0.8 is right
  8 times in 10. Add up those expected hits and misses and you have an expected precision or AUC.
- *Direct loss estimation* (DLE), for regression. Train a second model to predict the first one's absolute error from the inputs, then average its predictions on the new data.

I haven't run NannyML here (its last release needs a Python older than this project's). I built both ideas by hand. The DLE error model learned from May:

```python
import lightgbm as lgb
from taxi.data import load
from taxi.features import NUM

history = model.named_steps["history"]             # adds the route's usual minutes and miles
def enrich(d):
    return history.transform(d).assign(pred=model.predict(d))

may, june = enrich(load(["2024-05"])), enrich(load(["2024-06"]))
X = [*NUM, "PULocationID", "DOLocationID", "pred"]
err = lgb.LGBMRegressor(n_estimators=200, num_leaves=31, learning_rate=0.05, verbose=-1)
err.fit(may[X], (may["duration_min"] - may["pred"]).abs())
estimated_mae = err.predict(june[X]).mean()        # no June outcomes used
```

For June it estimated an MAE of 4.25, and the truth turned out to be 4.17. For January 2025 it estimated 4.20, and
the truth was 3.44. It failed for a reason NannyML's docs state plainly: both methods assume the
link between inputs and outcome has not changed. They handle covariate drift. They can't see concept drift. Use
them as a bridge until labels arrive, never as the replacement for labels.

<div class="old-anchor" id="classifiers-clusters-and-language-models"></div>

## If you came from the classification or unsupervised track

**Classifiers** need three extra signals: the base rate (share of positives), calibration, and precision and recall *at the threshold you use*.
I trained a small classifier for `is_late` (the trip will take more than 10 minutes
longer than the route's usual time in training; see [Part 7]({{ '/blog/2026/12/28/ds-pipeline-07-classification/' | relative_url }})),
calibrated it on April, and flagged trips with a probability of 0.3 or more.

{% include run-label.html run="yes" %}

| | May 2024 | June 2024 | Jan 2025 |
|---|---|---|---|
| share really late | 12.9% | 11.6% | 5.8% |
| average predicted probability | 10.4% | 10.0% | 10.0% |
| ROC AUC | 0.856 | 0.843 | 0.847 |
| precision of the flags | 62% | 59% | 35% |
| precision estimated by CBPE | 53% | 52% | 52% |

AUC is steady throughout, so a dashboard showing AUC alone would be green. Meanwhile about two out of three flags in January
are wrong. The *ranking* of trips survived. The *probabilities* did not, because late trips had halved and the model kept
predicting 10%.

In the terms of the drift table this is a change in base rate, and since the inputs hardly moved, its cause is
concept drift: "late" is measured against the route's usual time in training, and January's trips were quicker. Comparing the average predicted probability with the actual rate catches this in one line. The cure is to
recalibrate on recent labels or move the threshold, which is much cheaper than a new model.
([ML Atlas: Calibration](https://yaksh-patel.github.io/ml-guide/#calibration).)

**Clusters** have no truth to compare with, so watch the assignment itself: the share of rows in each cluster, the distance from
each row to its nearest centre, and for density methods the share labelled noise. I grouped pickup zones by the shape
of their day into four clusters, using January to March 2024, and set an alarm line at the 95th percentile of the distances in those
months.

| | March 2024 | June 2024 | Jan 2025 |
|---|---|---|---|
| zones with 500+ trips | 109 | 118 | 135 |
| beyond the distance line | 6% | 10% | 16% |
| zones that changed cluster | 4% | 7% | 8% |

More zones no longer look like any group, and more zones now have enough trips to be included at all, so some of them were never in the fit. That is a cue to look at the odd ones and perhaps
refit. When you do, cluster numbers will be shuffled, so match new clusters to old ones before anyone's
report changes meaning overnight. [Part 8]({{ '/blog/2026/12/28/ds-pipeline-08-unsupervised/' | relative_url }}) covers clustering itself.

## Applications built on large language models

**Applications built on large language models** keep all four layers and add some. Trace every step (prompt version, retrieved
documents, tool calls, tokens, cost), because one answer may involve ten calls. Pin the model version, since a hosted model can
change underneath you. Score a sample of answers for correctness and grounding, by people or by a
second model whose scores you have checked against people. Watch refusals, retries and thumbs-down. OpenTelemetry has
[conventions for generative AI](https://opentelemetry.io/docs/specs/semconv/gen-ai/), and
[MLflow Tracing](https://mlflow.org/docs/latest/genai/tracing/) records these steps. I haven't run either for this series.

## Alerts someone will act on

An alert interrupts a person. If nobody would do anything differently, it belongs on a dashboard. I replayed five rules over the fourteen live weeks:

{% include run-label.html run="yes" %}

| Rule, checked weekly | Weeks it fired |
|---|---|
| KS p-value below 0.05 on any of three inputs | 14 of 14 |
| PSI above 0.1 on any of the same inputs | 0 of 14 |
| PSI above 0.1 on day of week | 4 of 14 |
| average signed error beyond ±1 minute | 9 of 14 |
| skill below 15% | 1 of 14 |

The first rule cries wolf every week, and you would soon mute it. The second sleeps through everything. The third is a trap: the four weeks
are exactly the four that a month's edge cuts to five days, so it is really detecting missing weekdays. **Compare like with
like**: whole weeks with whole weeks.

The last two rules said something true. The bias rule fired in all nine May and June weeks, and the skill rule in New Year week.
I picked those two limits after seeing the data, so treat them as an illustration. The ±1 minute line would also have fired on March and April, inside the training data. Set yours from past weeks *before* you go live.

A good alert has:

- **an owner**, a named person or rota;
- **an action**, written in a short runbook the alert links to;
- **a severity**: *page* somebody only when users are being hurt now; open a *ticket* for anything that can wait for morning;
- **patience**: require two windows in a row, unless it is an outage;
- **a minimum sample**, so that 40 rows on a public holiday can't fire it.

Start with about five: the service SLO is burning, no predictions or no labels have arrived, an input's missing rate (or the share of rows a cleaning rule drops) has jumped, signed error is out of its
usual range, and performance has fallen below the simple baseline. Review them each quarter and delete those nobody acted on.

For the **dashboard**, use one page that reads from top to bottom like the four layers: traffic, errors and p95; missing rates and
the few most important features; error, bias and skill by week, with the same weeks last year in grey; then the business number. Mark every release as a vertical line. Add
one table of the worst segments.

## Tools

You can go far with a scheduled query and a chart: the drift scores in this post are a few dozen lines of Python. Reach for a tool when you have many models, or need reports
that other people can read.

{% include run-label.html run="no" %}

| Tool | What it is good for | Status, December 2026 |
|---|---|---|
| [Evidently](https://docs.evidentlyai.com/) | drift, quality and LLM reports and tests, from Python | open source, active; version 0.7.23 in September 2026 |
| [NannyML](https://github.com/NannyML/nannyml) | estimating performance without labels | open source; bought by Soda in 2025; last release July 2025, for Python below 3.13 |
| [whylogs](https://github.com/whylabs/whylogs) | small mergeable data profiles | last release December 2024, and the company behind it has closed. I wouldn't start with it |
| [Amazon SageMaker Model Monitor](https://docs.aws.amazon.com/sagemaker/latest/dg/model-monitor-availability-change.html) and [Clarify](https://docs.aws.amazon.com/sagemaker/latest/dg/clarify-availability-change.html) | drift and quality; bias and explanations | **closed to new customers since 30 July 2026**; existing customers can carry on, with no new features |
| [Model Monitoring](https://docs.cloud.google.com/gemini-enterprise-agent-platform/machine-learning/model-monitoring/overview) on Google's Gemini Enterprise Agent Platform (formerly Vertex AI) | input, output and attribution drift | v1 generally available, v2 in preview; v2 can also watch models served elsewhere |
| [Azure Machine Learning monitoring](https://learn.microsoft.com/en-us/azure/machine-learning/concept-model-monitoring) | data and prediction drift, data quality | available; attribution drift and model performance signals are in preview |
| [Databricks data profiling](https://docs.databricks.com/aws/en/data-governance/unity-catalog/data-quality-monitoring/data-profiling/) | drift and performance over a table of logged predictions | formerly Lakehouse Monitoring |

**If you are starting on AWS now**, don't plan around Model Monitor or Clarify, whatever an older tutorial says. AWS's guidance is to
use its open-source [SageMaker AI monitoring solutions](https://github.com/aws-samples/sample-aiops-on-amazon-sagemakerai/tree/main/monitoring), which
combine MLflow on SageMaker AI with Evidently for drift and quality, plus QuickSight for dashboards and CloudWatch for endpoint metrics and
alarms. For what Clarify did, it suggests computing the bias metrics yourself, since they are published formulas, and using the SHAP library for explanations.

Read a tool's defaults before trusting its verdict. Evidently, for example,
[switches from p-values to distances](https://docs.evidentlyai.com/metrics/customize_data_drift) above 1,000 rows, for the reason you saw above. I haven't run
any tool in this table here; the notes come from their docs and release pages.

## When to retrain, and on what

"Performance dropped, so retrain" is a guess until it's tested. There are four common triggers.

| Trigger | Works when | Weak spot |
|---|---|---|
| Schedule (monthly) | drift is steady, retraining is cheap | retrains when nothing changed, and waits when it did |
| Performance falls | labels arrive quickly | too late if labels take months |
| Drift crosses a line | labels are slow | input drift often doesn't hurt; concept drift doesn't show |
| A known event | a new price, law, product or region | someone has to tell you |

I'd use a schedule as the floor, and performance and known events on top. Drift should start an investigation, not a training job.

Then you choose the training window. **Expanding** keeps everything. **Sliding** keeps only the most recent months. I tested both, twice, with the same settings and 100,000 sampled
trips a month. The intervals are 95% bootstrap intervals that resample whole days.

**Scored on June 2024:**

{% include run-label.html run="yes" %}

| Trained on | MAE (min) | Change against shipped (min) |
|---|---|---|
| January–April (shipped) | 4.17 | |
| January–May (expanding) | 4.10 | −0.08 (−0.10 to −0.06) |
| March–May (sliding) | **4.06** | −0.12 (−0.16 to −0.07) |
| May only | 4.26 | +0.08 (+0.01 to +0.17) |

**Scored on 18–31 January 2025:**

{% include run-label.html run="yes" %}

| Trained on | MAE (min) | Change against shipped (min) |
|---|---|---|
| January–April 2024 (shipped) | **3.32** | |
| January–June 2024 (expanding) | 3.37 | +0.05 (+0.03 to +0.07) |
| April–June 2024 (sliding) | 3.62 | +0.30 (+0.24 to +0.35) |
| January 2024 only | 3.53 | +0.21 (+0.17 to +0.26) |
| 1–14 January 2025 only | 3.76 | +0.43 (+0.38 to +0.49) |
| January 2024 + 1–14 January 2025 | 3.42 | +0.10 (+0.05 to +0.15) |
| January–June 2024 + 1–14 January 2025 | 3.34 | +0.02 (−0.00 to +0.04) |

In June, retraining helped, and the recent window did best, though the gain is under 3%. In January, **nothing I tried beat the old model**. The likely reason is that its training months were
mostly winter, so it already matched. Adding May and June taught it slower summer streets, and it has no feature that says which season it is. The two weeks of fresh data were
relevant but few, and the row counts differ between these choices, so this compares realistic options rather than isolating recency.

So "always retrain on the newest data" would have made this model worse. What I'd try next is a full year or more of history,
plus the features it is missing: time of year, holidays, and how quickly the city has been moving over the last hour. The
last one could let the model follow a slow day without being retrained. I haven't tested these.

When you do retrain, hold out the newest labelled weeks, compare challenger and champion on the same rows with an interval, check the
segments, and send the winner through the [gate in Part 12]({{ '/blog/2026/12/28/ds-pipeline-12-cicd/' | relative_url }}).
Refit everything that was learned from data, including route medians, encoders, calibration and thresholds. A new model with old medians is a third, untested model.

### Feedback loops

A model changes the world it will later learn from. If drivers are sent around a street because the model predicts it is slow, the street gets quicker, and the next model learns that it was never slow. If
a recommender only shows ten items, only those ten collect clicks. Log what the model suggested *and* what was done, keep
the small random slice described earlier as a control, and be suspicious of a model that only ever gets better on data it helped create.

## When it goes wrong

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds13-action.html %}</div>
  <figcaption>Four questions, roughly in order of how cheap they are to answer. Retraining comes last.</figcaption>
</figure>

If users are being hurt right now, switch to the fallback first and ask the questions afterwards. Write the runbook on a calm day. This one is short enough to be read at 3 am:

```text
RUNBOOK: trip duration model
Owner: <name>    Backup: <name>
Predicts trip minutes at pickup, shown to the rider.
If wrong: bad arrival times. Nobody is charged more.

1. STOP THE HARM
   Switch the flag to the route-median fallback.
2. WHAT CHANGED?
   Last release, feature change, schema change.
   Any match: point the "champion" alias at the
   previous version. Check /health and a known trip.
3. IS IT THE DATA?
   Missing rates, row counts, newest timestamp,
   unknown zone ids, rows dropped by each rule.
4. HOW BAD?
   Error, bias, skill by week and borough.
   Since when? Who is affected?
5. TELL PEOPLE
   What, since when, who, next update at <time>.
6. AFTERWARDS, within a week
   Timeline, cause, what would have caught it
   sooner, one test and one alert to add. No blame.
```

Rolling back a model means rolling back its features too. If the new version came with a new feature definition, the old model needs the old one. That's the reason
[Part 10]({{ '/blog/2026/12/28/ds-pipeline-10-packaging/' | relative_url }}) ships the two together. Practise the rollback once before you
need it, and time it.

### Retiring a model

Set a review date at launch. Retire the model when it no longer beats the baseline, when the decision it serves is gone, or when nobody will own it. Find everyone who
reads its output (the logs tell you), switch them over, run with no traffic for a while, then turn it off. Keep the artefact, the model
card and the prediction history for as long as your rules require, and delete the endpoint, the schedule and the credentials.

## Which one when

| Your situation | Do this first |
|---|---|
| First model, small team | JSON logs, a prediction table, one weekly query for error and bias against the baseline |
| Labels within hours or days | make performance the main alert; use drift to explain it |
| Labels take months | input checks and drift, proxies, a labelled sample, performance estimation as a bridge |
| Batch scoring, no endpoint | row counts, freshness and distribution checks at the end of each run; stop the run before bad scores are published |
| Few rows a day | longer windows, KS or chi-square p-values are fine, read individual cases |
| Strong seasons | compare with the same weeks last year; train on a full year |
| High stakes for people | segment and fairness checks on every review, human appeal, a longer audit trail |

## Mistakes I'd watch for

1. **Watching only the inputs.** The largest failure in this data, two minutes of bias in May, was invisible there.
2. **Reporting error without a baseline.** January 2025 had the lowest MAE and the lowest skill at once.
3. **Alerting on p-values at scale.** It fired in 14 weeks out of 14.
4. **Blaming the world before the pipeline.** Check nulls, units, and what your own cleaning rules removed.
5. **Calling a season a shift.** Look at the same weeks last year before retraining.
6. **Watching AUC alone.** It stayed near 0.85 while precision fell from 62% to 35%.
7. **Scoring before labels have matured.** The early ones are the easy ones.
8. **Retraining automatically into production.** Retrain automatically if you like, but promote through a gate.

## Checklist

- Every prediction is stored with its id, time, model version, features, raw score and action.
- Logs are structured, carry a request id, and hold no personal data you can't justify.
- Outcomes are joined by key, and the labelled share is reported next to every score.
- The service has an SLO, and p95 latency and error rate are on a chart.
- Missing rates and unknown categories are counted live for every input, and dropped rows for every cleaning rule.
- Drift thresholds come from your own ordinary weeks, with equal-length windows.
- Error, bias and baseline error are tracked by week and by segment.
- Classifiers: base rate, calibration, and precision and recall at the real threshold. Clusters: sizes, distances to centre, share of noise.
- Each alert has an owner, an action, a severity and a minimum sample.
- The retraining window was chosen by a test on recent held-out weeks.
- A rollback has been rehearsed, a simple fallback exists, and the model has a review date.

## The whole series on one page

This is the pipeline end to end. If every line under a stage is true for your project, move on. If not, the link goes to the part that explains it. For the steps as a flow chart, with the tools and cloud services, see [the pipeline on one sheet]({{ '/blog/pipeline-sheet/' | relative_url }}).

**[1. The map]({{ '/blog/2026/12/28/ds-pipeline-01-the-map/' | relative_url }})**

- This needs a model: a rule or a query was considered first.
- The kind of problem is named: regression, classification, unsupervised, or something this series doesn't cover.

**[2. Framing and setup]({{ '/blog/2026/12/28/ds-pipeline-02-framing-and-setup/' | relative_url }})**

- One sentence says what is predicted, for what unit, at which moment, and what is done with it.
- The cost of each kind of mistake is written down, and a simple baseline is scored.
- The project has version control, a locked environment, and no secrets in the repository.

**[3. Raw data to a training table]({{ '/blog/2026/12/28/ds-pipeline-03-raw-data/' | relative_url }})**

- Raw data is kept unchanged, and each cleaning rule reports how many rows it removed.
- Joins are checked for lost and duplicated rows, and use only what was known at the time.
- A schema check fails loudly, and the load can be rerun safely.

**[4. EDA and preprocessing]({{ '/blog/2026/12/28/ds-pipeline-04-eda-preprocessing/' | relative_url }})**

- The split was made first, and it copies how the model will be used.
- You know why values are missing, not only how many.
- Every learned step (imputer, scaler, encoder) is fitted on training data, inside a pipeline.

**[5. Feature engineering and selection]({{ '/blog/2026/12/28/ds-pipeline-05-features/' | relative_url }})**

- Every feature exists at the moment of prediction.
- History features look only backwards, and selection happens inside cross-validation.

**One track: [6. Regression]({{ '/blog/2026/12/28/ds-pipeline-06-regression/' | relative_url }}),
[7. Classification]({{ '/blog/2026/12/28/ds-pipeline-07-classification/' | relative_url }}) or
[8. Unsupervised]({{ '/blog/2026/12/28/ds-pipeline-08-unsupervised/' | relative_url }})**

- The metric matches the decision, and several models were compared on the same data.
- Regression: residuals were read, and predictions carry an interval where the decision needs one.
- Classification: probabilities are calibrated, and the threshold comes from costs or capacity.
- Unsupervised: the groups are stable when resampled, and someone can use them.
- Results were broken down by segment.

**[9. Tuning and the final model]({{ '/blog/2026/12/28/ds-pipeline-09-tuning-final-model/' | relative_url }})**

- The search had a budget, and every run was tracked.
- The test set was used once.
- A model card states what the model is for, how well it works, and where it doesn't.

**[10. Packaging]({{ '/blog/2026/12/28/ds-pipeline-10-packaging/' | relative_url }})**

- Model, features, schema and versions travel together.
- The service validates its inputs and reports which version answered.

**[11. Cloud and deployment]({{ '/blog/2026/12/28/ds-pipeline-11-cloud-deployment/' | relative_url }})**

- Batch was considered before an always-on endpoint.
- Access is least-privilege, spending has an alert, and the release can be reversed.

**[12. CI/CD and automation]({{ '/blog/2026/12/28/ds-pipeline-12-cicd/' | relative_url }})**

- Tests cover code, data and model quality, and the fast ones run on every change.
- A new model is promoted by a rule agreed beforehand.

**13. Monitoring and logging (this part)**

- Predictions meet their outcomes, and somebody looks every week. The checklist above has the rest.
- What you learn goes back to Part 2, where the next version starts.

## What to build next

Reading gives you the words. Building one small thing gives you the rest. Pick a dataset that is
**published regularly**, so that new data keeps arriving and you can monitor for real: bike-share trips, air quality, energy demand, flight delays or the next taxi months. Then:

1. **Frame it on one page** and score the simplest baseline. Stop here if the baseline is good enough.
2. **Build the table** with one script that can be rerun, plus five data checks.
3. **Fit two models**, one linear and one boosted, on a time-based split. Write down where each one fails.
4. **Package the better one** behind an API or a nightly batch job, with ten tests that run on every push.
5. **Deploy it somewhere cheap**, with a budget alert. A scheduled batch job is a perfectly good deployment.
6. **Keep it alive for two months.** Store predictions, join outcomes, and write a weekly note of three lines: error, bias, what changed.
7. **Retrain once, through a gate**, and write down whether it helped.

Step 6 is the easiest one to skip, and it is the one I'd ask about. A plain model that has been
watched for eight weeks shows more than a clever one in a notebook.

After that, go deeper where the project hurt: time series if the features were hard, experiments and causal inference if the question was
really "what happens if we act?", one cloud learned properly if it was the infrastructure.

## Go deeper

- [Google SRE Book: Monitoring Distributed Systems](https://sre.google/sre-book/monitoring-distributed-systems/): how to choose what to watch and when to page someone. It's about software services, and nearly all of it applies.
- [The ML Test Score](https://research.google/pubs/the-ml-test-score-a-rubric-for-ml-production-readiness-and-technical-debt-reduction/): 28 tests and monitoring needs for scoring how ready a system is for production.
- [Failing Loudly](https://arxiv.org/abs/1810.11953): an empirical comparison of ways to detect dataset shift, including the classifier idea.
- [A critical review of population stability testing](https://arxiv.org/abs/2303.01227): what is wrong with the PSI thresholds, and alternatives.
- [Prometheus: alerting practices](https://prometheus.io/docs/practices/alerting/): a short page on keeping alerts few and about symptoms.
- [ML Atlas: MLOps & Deployment](https://yaksh-patel.github.io/ml-guide/#mlops): my study notes on the same ground, with more on serving.
- [ML Atlas: A/B Testing & Experimentation](https://yaksh-patel.github.io/ml-guide/#abtest): for proving that a new model helps the business and not only the metric.
