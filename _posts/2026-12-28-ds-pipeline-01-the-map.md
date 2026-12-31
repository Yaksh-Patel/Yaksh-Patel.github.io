---
title: "Part 1: The map"
date: 2026-12-28
categories: [ml-systems]
tags: [data-science-pipeline, mlops, machine-learning, nyc-taxi]
series: ds-pipeline
part: 1
read_time: 24
excerpt: "Thirteen parts that take one real dataset from a raw file to a monitored model: every stage, three modelling tracks, and the three big clouds side by side."
card_include: diagram-ds01-map.html   # sketch thumbnail on the post card
card_viewbox: "0 88 880 440"           # frame the whole circuit, drop the two margin notes
---

This is the first of thirteen parts, and it does no modelling. You arrive with a
rough idea that data science is "get data, train a model, deploy it". You leave with
the full route: every stage, what each one hands to the next, which three of the
thirteen parts are alternatives, and where to start if you only need some of it.
Every later part assumes this page and nothing more.

<aside class="in-short" aria-label="In short" markdown="1">

**In short** (average miss, MAE, in minutes on May 2024, the test month)

- The same guess for every trip misses by 9.41 minutes and the finished model by 4.30. [One number, followed all the way](#one-number-followed-all-the-way)
- Knowing the route's usual time removed 3.8 of those minutes, with no model. A model removed another 1.0. Tuning and one more month of data removed 0.3. [One number](#one-number-followed-all-the-way)
- The share of late trips rose from 7.4% in training to 10.1% in April and 12.9% in May. [The running example](#the-running-example)
- Parts 2 to 5 and 9 to 13 are for everyone. Pick one of 6, 7 or 8. [How to read it](#how-to-read-it)

</aside>

<details class="toc" markdown="1">
<summary>On this page</summary>

* toc
{:toc}

</details>

## The whole pipeline on one page

A **pipeline** is the chain of steps that turns raw data into a prediction someone
acts on, written as code so it can run again without you. Here is all of it.

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds01-map.html %}</div>
  <figcaption>One lap of the series. Ink is the route everyone shares, the three colours are the tracks you choose between, and the red dashes are what monitoring sends back.</figcaption>
</figure>

For every step inside these stops, with its tools and cloud services, see
[the pipeline on one sheet]({{ '/blog/pipeline-sheet/' | relative_url }}).
Two more pages to keep open, both at the end of Part 13:
[the whole series as a checklist]({{ '/blog/2026/12/28/ds-pipeline-13-monitoring/#the-whole-series-on-one-page' | relative_url }}) and
[what to build next]({{ '/blog/2026/12/28/ds-pipeline-13-monitoring/#what-to-build-next' | relative_url }}), a first project of your own.

Read it as a circuit. The top row is the work of finding a model. Framing
([Part 2]({{ '/blog/2026/12/28/ds-pipeline-02-framing-and-setup/' | relative_url }}))
turns a business question into a prediction problem and sets up the project. Raw data
([Part 3]({{ '/blog/2026/12/28/ds-pipeline-03-raw-data/' | relative_url }})) turns
files, databases and feeds into one clean table; this is the ETL step, short for
extract, transform, load. EDA, short for exploratory data
analysis, and preprocessing
([Part 4]({{ '/blog/2026/12/28/ds-pipeline-04-eda-preprocessing/' | relative_url }}))
split that table, study it and repair it. Features
([Part 5]({{ '/blog/2026/12/28/ds-pipeline-05-features/' | relative_url }})) builds
the columns the model will learn from, and throws away the ones that do not help.

Then the route forks, and you pick one lane. Regression
([Part 6]({{ '/blog/2026/12/28/ds-pipeline-06-regression/' | relative_url }}))
predicts a number. Classification
([Part 7]({{ '/blog/2026/12/28/ds-pipeline-07-classification/' | relative_url }}))
predicts a category. Unsupervised learning
([Part 8]({{ '/blog/2026/12/28/ds-pipeline-08-unsupervised/' | relative_url }}))
finds structure when there is no answer column to predict. Each of the three is
written to stand alone, so you never need to read a track you are not on.

The lanes merge at
[Part 9]({{ '/blog/2026/12/28/ds-pipeline-09-tuning-final-model/' | relative_url }}),
where one model is tuned, checked once against data it has never seen, and signed
off. The bottom row is the work of running that model. Packaging
([Part 10]({{ '/blog/2026/12/28/ds-pipeline-10-packaging/' | relative_url }})) wraps
it with its code and dependencies. Deployment
([Part 11]({{ '/blog/2026/12/28/ds-pipeline-11-cloud-deployment/' | relative_url }}))
puts it where requests or nightly jobs can reach it. Automation
([Part 12]({{ '/blog/2026/12/28/ds-pipeline-12-cicd/' | relative_url }})) makes
testing, releasing and retraining repeatable. Monitoring
([Part 13]({{ '/blog/2026/12/28/ds-pipeline-13-monitoring/' | relative_url }}))
watches the service, the data and the predictions.

Three things on the sketch matter more than the stops themselves.

**The blue hand-overs.** Every stage ends by passing a concrete thing to the next: a
written brief, a clean table, a set of splits with a preprocessing recipe, a feature
table, one chosen model, a container image, a running service, a pipeline, alerts.
If you cannot name what a stage produced, the stage is not finished. Projects often
stall at a hand-over nobody defined, and the classic one is the model file emailed to
an engineer with no code, no schema and no versions.

**The fork.** Parts 2 to 5 and 9 to 13 are the same whatever you are predicting. Only
the middle changes, and it changes a lot: the baselines, the assumptions worth
testing, the metrics and the ways a result can fool you are different for a number, a
category and a clustering.

**The red dashes.** A deployed model starts ageing on the day it ships, because the
world it learned from keeps moving. Monitoring closes the loop in two ways. The short
loop retrains the same recipe on newer data. The long loop goes back to the data
stage, because sometimes the data itself has changed: a new column appears, a field
starts arriving empty, a rule in the real world is rewritten. Both loops happen in
the running example, and Part 13 measures them.

## Who this is for

The series is for someone who is, or wants to be, a full-stack data scientist: a
person who can take a question from a meeting to a monitored model without the work
dying at a hand-over. You need basic Python and some patience. You do not need
experience with any stage. Each part defines its terms at first use, explains why a
step exists before showing how, and shows code that was run on real data.

If you are experienced, the series aims to be something you would hand to a new
colleague without caveats. The tables, checklists and mistakes sections are written
to be returned to.

It is not a course in the mathematics of each algorithm. For that I link to my
[ML Atlas](https://yaksh-patel.github.io/ml-guide/) wherever a concept has a page
there, and each part says enough to stand without the link. It is also not about
large language models. The pipeline for a system built on a hosted LLM shares the
framing, evaluation, deployment and monitoring ideas, but its middle is different
enough to deserve its own treatment
([ML Atlas: LLMs](https://yaksh-patel.github.io/ml-guide/#llm)).

## How to read it

Read the shared parts in order and take one track. The tracks are alternatives, and
each restates in a line or two anything it needs from the others.

| If you are | Read | Skip |
|---|---|---|
| Predicting a number (price, duration, demand) | 1, 2, 3, 4, 5, **6**, 9, 10, 11, 12, 13 | 7, 8 |
| Predicting a category (yes or no, which class) | 1, 2, 3, 4, 5, **7**, 9, 10, 11, 12, 13 | 6, 8 |
| Looking for groups, structure or odd cases, with no labels | 1, 2, 3, 4, 5, **8**, 9, 10, 11, 12, 13 | 6, 7 |
| Already modelling, and need production | 1 (this page), then 9, 10, 11, 12, 13 | 2 to 8, until you need them |

Unsupervised readers can read Part 9 lightly: tuning without labels and the sign-off
list apply, the test-set ceremony does not. Part 8 says which later sections matter
for you.

If you are on the production path, read the running example below before Part 9, so
the model those parts package and deploy is familiar.

## The running example

One dataset runs through all thirteen parts: the yellow taxi trip records that New
York City's Taxi and Limousine Commission (TLC) publishes every month as Parquet
files, on its
[trip record data page](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page).
It is public, large enough to make you think about memory, and dirty in ways that
real data is dirty.

The setting is the moment a passenger gets in. Three questions are asked at that
moment, one per track:

- **Regression:** how many minutes will this trip take?
- **Classification:** will it run more than 10 minutes over what this route usually
  takes?
- **Unsupervised:** which pickup zones behave alike, and which trips look odd?

"At that moment" is a real constraint. The metered distance, the fare, the tolls and
the tip do not exist yet at pickup. A model that uses them scores beautifully and is
useless, which is **leakage**, and Part 4 demonstrates it.

The facts below come from a short script, `parts/part01_map.py`, in the companion
repository at
[github.com/Yaksh-Patel/ds-pipeline-nyc-taxi](https://github.com/Yaksh-Patel/ds-pipeline-nyc-taxi),
where every part's full scripts live. The heart of it:

```python
import duckdb

from taxi.data import RAW, splits
from taxi.features import ZonePairHistory, is_late

f = f"{RAW}/yellow_tripdata_2024-01.parquet"
print(duckdb.sql(f"""
    SELECT count(*) AS trips,
           round(avg((passenger_count IS NULL)::INT), 3) AS no_passenger_count
    FROM '{f}'"""))

# Jan-Mar, Apr and May 2024: 100,000 clean trips a month
train, valid, test = splits()
# each route's usual minutes, learned from the training months only
usual = ZonePairHistory().fit(train)

print(train["duration_min"].median())           # 12.13
print(is_late(usual.transform(test)).mean())    # 0.129
```

`taxi` is the small shared package every part imports. `splits()` returns the cleaned
table already divided by month, and `ZonePairHistory` learns each route's usual
duration from the training months. Both are explained where they belong, in Parts 3
to 5.

I directed this code and AI coding tools wrote most of it, as with my other public projects.

What that script found:

| Fact | Value | Where it matters |
|---|---|---|
| Trips in one raw monthly file | 2.96 million (Jan 2024) to 3.72 million (May 2024) | Part 3: reading files this size |
| Columns in a raw file | 19 in 2024, 20 in Jan 2025 | Part 3: a new congestion fee column arrives |
| Raw trips that survive the cleaning rules | 95.7% to 96.8% in the 2024 months, 93.3% in Jan 2025 | Part 3: what each rule removes |
| Raw trips with no `passenger_count` | 4.7% (Jan 2024), 11.9% (Mar 2024), 15.5% (Jan 2025) | Part 4: missing data that is not random |
| Trip duration, training months | median 12.1 min, mean 15.5; one in ten under 4.9, one in ten over 29.8 | Part 6: a skewed target |
| Pickup zones seen in training | 236, with 90% of pickups in Manhattan | Part 5: high-cardinality categories |
| Routes (pickup and drop-off pairs) in training | 11,158, of which 4,181 have five or more trips | Part 5: history features and rare routes |
| Trips that count as late | 7.4% train, 10.1% validation, 12.9% test | Part 7: an imbalanced target that moves |

Each month's raw file is cleaned and 100,000 trips are sampled from it. January to
March 2024 are for training, April for validation, May for the final test. June 2024
and January 2025 are kept out of all modelling until Part 13; their raw files appear
earlier only to show how the data itself changes.

Two rows in that table deserve a second look. The late rate climbs from 7.4% to
12.9% across the splits. Part of that is mechanical: the "usual time" is computed
from the training trips, so they are judged against their own median. The rest is
real. The median trip lengthens from 11.7 minutes in January to 13.5 in May, so a
model trained on winter is tested on a slower city. A random split would have hidden
this, which is why the series splits by month.

The other is January 2025. New York started charging for entry to the Manhattan
congestion zone on 5 January 2025, and that month's file gains a column that did not
exist when the model was trained. That is the long red loop on the map, in real
data.

### One number, followed all the way

The regression track's metric is mean absolute error (MAE): the average size of the
miss, in minutes. The same number is carried through the whole series, and it tells
a story before any detail does.

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds01-ladder.html %}</div>
  <figcaption>Mean absolute error on the test month, May 2024, for five ways of predicting trip duration. Lower is better.</figcaption>
</figure>

Guessing the overall median for every trip misses by 9.41 minutes on the test month.
Looking up the usual time for the route, with no model at all, misses by 5.59. A
gradient-boosted tree model (LightGBM) with default settings gets to 4.63, tuning it
to 4.40, and refitting on one more month of data to 4.30.

These are test-month figures, shown early as a preview. They are measured in Part 9, where May
is opened once, after every choice has been made on April; nothing in the series was chosen by
looking at them.

So one good idea about the data removed 3.8 minutes of error, a model on top removed
another 1.0, and tuning and extra data together removed 0.3. That ordering is normal.
It is why five of the thirteen parts come before any model is fitted, and why Part 2
insists on a baseline before anything else.

### Numbers you will meet

The same model has more than one correct error figure, because the month, the rows and the
settings differ. This is the key. Every figure is a mean absolute error in minutes, for the
same task: trip duration, predicted at pickup.

| MAE (min) | Month | Model, and what it learned from | Explained in |
|---|---|---|---|
| 5.31 | April | Route median, no model<br>100,000 trips, January to March | [Part 6]({{ '/blog/2026/12/28/ds-pipeline-06-regression/' | relative_url }}#baselines-first) |
| 4.97 | April | Route median, no model<br>300,000 trips, January to March | [Part 2]({{ '/blog/2026/12/28/ds-pipeline-02-framing-and-setup/' | relative_url }}#baselines-before-models) |
| 4.20 | April | LightGBM on absolute error, 500 trees<br>100,000 trips, January to March | [Part 6]({{ '/blog/2026/12/28/ds-pipeline-06-regression/' | relative_url }}#the-bake-off) |
| 4.12 | April | The same, on squared error<br>100,000 trips, January to March | [Part 6]({{ '/blog/2026/12/28/ds-pipeline-06-regression/' | relative_url }}#the-bake-off) |
| 4.10 | April | LightGBM, default settings<br>300,000 trips, January to March | [Part 5]({{ '/blog/2026/12/28/ds-pipeline-05-features/' | relative_url }}#what-makes-a-good-feature) |
| 4.05 | April | The same, with zones declared as categories<br>300,000 trips, January to March | [Part 4]({{ '/blog/2026/12/28/ds-pipeline-04-eda-preprocessing/' | relative_url }}#leakage-measured) |
| 3.90 | April | LightGBM, tuned<br>300,000 trips, January to March | [Part 9]({{ '/blog/2026/12/28/ds-pipeline-09-tuning-final-model/' | relative_url }}#the-test-set-once-and-the-refit) |
| 5.59 | **May** | Route median, no model<br>300,000 trips, January to March | [Part 9]({{ '/blog/2026/12/28/ds-pipeline-09-tuning-final-model/' | relative_url }}#the-test-set-once-and-the-refit) |
| 5.50 | **May** | Route median, no model<br>400,000 trips, January to April | [Part 9]({{ '/blog/2026/12/28/ds-pipeline-09-tuning-final-model/' | relative_url }}#segments-the-model-card-and-sign-off) |
| 4.63 | **May** | LightGBM, default settings<br>300,000 trips, January to March | [Part 9]({{ '/blog/2026/12/28/ds-pipeline-09-tuning-final-model/' | relative_url }}#the-test-set-once-and-the-refit) |
| 4.40 | **May** | LightGBM, tuned<br>300,000 trips, January to March | [Part 9]({{ '/blog/2026/12/28/ds-pipeline-09-tuning-final-model/' | relative_url }}#the-test-set-once-and-the-refit) |
| 4.30 | **May** | The final model: tuned, then refitted<br>400,000 trips, January to April | [Part 9]({{ '/blog/2026/12/28/ds-pipeline-09-tuning-final-model/' | relative_url }}#refit-on-everything) |

A rule of thumb: April figures are for choosing, May figures are the final test. Compare two
figures only when the month and the training rows are the same.

## What kind of problem you have

Machine learning problems are sorted by what the answer looks like and whether you
have past answers to learn from. Getting this right matters, because it decides the
metric, and the metric decides what "better" means.

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds01-track.html %}</div>
  <figcaption>Three questions put you on a track. The blue lines are the same decision made for the taxi data.</figcaption>
</figure>

A **label** (or target) is the right answer for a past case, stored next to it.
Learning from labelled cases is **supervised** learning. Learning from the inputs
alone is **unsupervised**.

| Kind | The answer is | Example |
|---|---|---|
| Regression (Part 6) | a number | minutes a trip will take |
| Binary classification (Part 7) | one of two classes | late or on time |
| Multiclass classification (Part 7) | one of several classes | short, medium or long trip |
| Multilabel classification (Part 7, briefly) | any number of tags at once | topics of a support ticket |
| Ranking | an order, best first | search results |
| Forecasting | future values of a series | trips per hour next week |
| Clustering (Part 8) | a group, with no labels given | zones with similar demand |
| Dimensionality reduction (Part 8) | fewer columns that keep the shape | 24 hourly demand columns squeezed to two |
| Anomaly detection (Part 8) | how unusual a case is | a very short trip with a very long metered distance |

Ranking and forecasting have no part of their own. For ranking, start from Part 7 and
continue with
[ML Atlas: Recommendation](https://yaksh-patel.github.io/ml-guide/#bipartite). For
forecasting, start from Part 6 and continue with
[ML Atlas: Time Series](https://yaksh-patel.github.io/ml-guide/#timeseries).

The same data often supports several kinds, and the choice follows the decision
being made. A dispatcher who needs an arrival time needs regression. A dispatcher who
can only act on a warning needs classification, and can get it either directly or by
thresholding a regression. I prefer to model the thing the decision uses, and Part 2
covers how to work that out.

A few kinds sit outside the series. Estimating what an action causes, as opposed to
predicting what will happen, is causal inference
([ML Atlas: Causal Inference](https://yaksh-patel.github.io/ml-guide/#causal)).
Learning by trial and reward is reinforcement learning. Producing text or images is
generative modelling. The stages on the map still apply to all three, and the tracks
do not.

For the vocabulary of learning paradigms in more depth, see
[ML Atlas: ML Paradigms](https://yaksh-patel.github.io/ml-guide/#mlconcepts).

## When not to use ML

The first question on the decision path is the one most often skipped. A model is a
permanent cost: it needs data pipelines, retraining, monitoring and someone who
understands it. Before paying that, check whether you are in one of these situations.

| Situation | Do this instead |
|---|---|
| The rule is known and stable (tax, eligibility, a formula) | Write the rule. It is exact, cheap and explainable. |
| A lookup answers it | Use the lookup. The route median above beat the naive guess by 3.8 minutes with one `GROUP BY`. |
| Nobody will act differently whatever the prediction says | Stop. There is no decision, so there is no value. |
| There are no past answers and no way to collect them | Collect labels first, or use Part 8's methods to explore. |
| A few hundred rows and a high-stakes decision | A simple, well-understood statistical model, or a person. |
| Every error is unacceptable | ML is wrong some of the time by design. Use it to assist, with a human or a rule making the call. |
| The outcome you would predict is something you control | You need an experiment ([ML Atlas: A/B Testing](https://yaksh-patel.github.io/ml-guide/#abtest)). |

A useful habit: build the rule or the lookup anyway. If ML turns out to be the right
call, that is your baseline, your fallback when the model service is down, and the
yardstick that tells you how much the model is worth.

## Stage by stage

The map again, as two tables you can come back to. The first is what each stage is
for.

| Part | Question it answers | What comes out |
|---|---|---|
| 2 Framing | What are we predicting, when, and is it worth it? | A brief, a baseline, a reproducible project |
| 3 Raw data (ETL) | Where is the data, and can I trust it? | One clean, validated table |
| 4 EDA, prep | What is in the table, and what needs fixing? | Splits and a preprocessing recipe |
| 5 Features | Which columns carry the signal? | A feature table and its code |
| 6, 7, 8 A track | Which model family, judged by which metric? | A shortlist with honest scores |
| 9 Final model | Which settings, and is it good enough to ship? | One model, a test score, a model card |
| 10 Packaging | How does it run on a machine that is not mine? | A versioned model, a service, an image |
| 11 Deployment | Where does it run, and how is it reached? | A batch job or a live endpoint |
| 12 Automation | How do changes ship without me? | Tests, a release pipeline, a retraining pipeline |
| 13 Monitoring | Is it still working, and how would I know? | Logs, dashboards, alerts |

The second is the common open-source tools at each stage. Each part compares the
alternatives.

| Part | Common tools |
|---|---|
| 2 Framing | Git, uv, ruff, pre-commit |
| 3 Raw data (ETL) | SQL, DuckDB, pandas, Polars, Spark, dbt, Airflow |
| 4 EDA, prep | pandas, matplotlib, scikit-learn |
| 5 Features | scikit-learn, Feast |
| 6, 7, 8 A track | scikit-learn, statsmodels, LightGBM, XGBoost |
| 9 Final model | Optuna, Hyperopt, MLflow, SHAP |
| 10 Packaging | joblib, ONNX, MLflow, FastAPI, Docker |
| 11 Deployment | a cloud platform, Kubernetes |
| 12 Automation | pytest, GitHub Actions, Terraform |
| 13 Monitoring | Prometheus, Grafana, Evidently |

An **artefact** is any file a stage produces that a later stage depends on: a table,
a fitted model, an image. CI/CD stands for continuous integration and continuous
delivery: every change is tested automatically, and what passes can be released
automatically.

### The same stages on three clouds

Most teams run this on Amazon Web Services (AWS), Google Cloud or Microsoft Azure.
The services differ in name far more than in purpose, so it pays to learn the purpose
once. This is the short version. Part 3 has the full table for data services and
Part 11 for ML services.

| Stage | AWS, Google Cloud, Azure |
|---|---|
| Store raw files | **AWS:** Amazon S3<br>**Google:** Cloud Storage<br>**Azure:** Azure Blob Storage |
| Query at scale (warehouse) | **AWS:** Amazon Redshift<br>**Google:** BigQuery<br>**Azure:** Microsoft Fabric, Azure Synapse Analytics |
| Transform data | **AWS:** AWS Glue<br>**Google:** Dataform<br>**Azure:** Fabric notebooks |
| Schedule the steps | **AWS:** Amazon MWAA (managed Airflow)<br>**Google:** Managed Service for Apache Airflow<br>**Azure:** Azure Data Factory |
| Train, tune, register, serve | **AWS:** Amazon SageMaker AI<br>**Google:** Gemini Enterprise Agent Platform<br>**Azure:** Azure Machine Learning |
| Store container images | **AWS:** Amazon ECR<br>**Google:** Artifact Registry<br>**Azure:** Azure Container Registry |
| Run a container | **AWS:** Amazon ECS on AWS Fargate<br>**Google:** Cloud Run<br>**Azure:** Azure Container Apps |
| Build and release | **AWS:** AWS CodePipeline<br>**Google:** Cloud Build<br>**Azure:** Azure Pipelines |
| Service metrics and logs | **AWS:** Amazon CloudWatch<br>**Google:** Cloud Monitoring<br>**Azure:** Azure Monitor |
| Model monitoring | **AWS:** open-source monitoring solutions on SageMaker AI, with Amazon CloudWatch<br>**Google:** Model Monitoring (part of Agent Platform)<br>**Azure:** Azure Machine Learning model monitoring |

Cloud names change, so check any name against the provider's documentation before it
goes in a design document. Three have changed recently. Amazon SageMaker became
[Amazon SageMaker AI](https://docs.aws.amazon.com/sagemaker/latest/dg/whatis.html) in
December 2024. Google's Vertex AI became
[Gemini Enterprise Agent Platform](https://docs.cloud.google.com/gemini-enterprise-agent-platform/release-notes)
in April 2026, and its ML features now carry that name (Agent Platform Pipelines, Model
Registry on Agent Platform and so on). Cloud Composer is now
[Managed Service for Apache Airflow](https://docs.cloud.google.com/composer/docs).
You will meet the old names in most tutorials for years.

Services are also retired, which matters more than a rename. Amazon SageMaker Model
Monitor, the AWS answer in the last row of most tutorials, is
[no longer open to new customers](https://docs.aws.amazon.com/sagemaker/latest/dg/model-monitor-availability-change.html).
Existing users keep it. For everyone else AWS now points to open-source monitoring
solutions that run in your own account, built on MLflow and Evidently, with Amazon
CloudWatch for the service metrics. Part 13 compares these tools, and works the drift
checks out by hand so you can see what they do.

Nothing in the series needs a cloud account. Everything up to Part 10 runs on a
laptop, and the cloud parts show commands that follow the official documentation.

## Words used throughout

Two short glossaries. The first is the things you make. The second is the ways a
project goes wrong, each of which gets a full treatment later.

### What you build

| Word | Meaning |
|---|---|
| Feature | An input column the model learns from |
| Target, label | The answer column the model learns to predict |
| Training, validation, test sets | Data to fit on, data to choose between options on, data touched once at the end |
| Baseline | The simplest sensible prediction, which any model must beat |
| Hyperparameter | A setting you choose before fitting, such as tree depth |
| Artefact | A file one stage produces and a later one needs |
| Pipeline | Steps chained in code so the same thing happens every run |
| Inference, scoring, serving | Using a fitted model on new cases |
| Batch and online | Scoring many cases on a schedule; scoring one case on request |
| Endpoint | A web address that accepts a case and returns a prediction |
| Registry | A versioned store, for models or for container images |
| Container image | A model service frozen together with everything it needs to run |

### What goes wrong

| Word | Meaning | Where |
|---|---|---|
| Leakage | The model sees something in training it will not have when it predicts | Part 4 |
| Overfitting | Learning the training data's noise, so new data scores worse | Parts 6 to 9 |
| Training/serving skew | Features computed one way in training and another way in production | Parts 5, 10 |
| Data drift | The inputs change: new values, new mix, new missingness | Part 13 |
| Concept drift | The link between inputs and answer changes | Part 13 |
| Technical debt | Shortcuts that make every later change slower and riskier | Part 12 |

## Who owns what

"Full-stack" does not mean doing every job alone. It means understanding the whole
route well enough that nothing falls between two people. In most companies the work
is shared roughly like this.

| Role | Owns | On the map |
|---|---|---|
| Data engineer | Getting data in, making it reliable and queryable | 3, and the plumbing under 5 |
| Data analyst | Describing what happened, dashboards, ad hoc questions | 2 and 4 |
| Data scientist | Framing, features, modelling, evaluation, explaining results | 2 to 9 |
| ML engineer | Turning a model into a service that is fast, tested and automated | 9 to 13 |
| Platform or DevOps engineer | The shared infrastructure: clusters, networks, access, CI/CD | under 11 and 12 |

The boundaries move with company size. In a small team one person covers three rows.
In a large one each row is a department with its own tools and standards.

What a full-stack data scientist always owns is the correctness of the model's
journey: that the features in production are the features that were trained on, that
the metric measured offline is the one the business cares about, and that someone is
watching after launch. You can borrow a platform engineer's cluster. You cannot hand
over the question of whether the model is still right.

In practice that means being able to do Parts 2 to 9 well, Parts 10 and 13 competently,
and Parts 11 and 12 well enough to read a deployment and a pipeline, ask for the right
thing and spot a missing piece.

## From notebook to automated

Projects do not jump from a notebook to a fully automated system, and most should
not try. It helps to know which level you are on and what the next one buys.

| Level | What it looks like | What breaks |
|---|---|---|
| 0 Notebook (Part 2) | One person, one notebook, a model file on a laptop | Nobody else can rerun it, including you in six months |
| 1 Reproducible (Parts 2 to 9) | Code in Git, pinned environment, data built by script, fixed splits | Still trained and released by hand |
| 2 Packaged (Parts 10, 11) | A versioned model behind a tested service, in a container | Releases are manual and nobody watches it |
| 3 Automated release (Part 12) | Tests and deployment run on every change, with a rollback | The model goes stale silently |
| 4 Monitored and retrained (Parts 12, 13) | Drift and quality are tracked, retraining is triggered and gated | Mostly the cost of running it |

These five levels are my own shorthand for the series. Google describes
[three levels](https://docs.cloud.google.com/architecture/mlops-continuous-delivery-and-automation-pipelines-in-machine-learning)
(manual process, ML pipeline automation, CI/CD pipeline automation) and Microsoft
[five](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/mlops-maturity-model),
from "No MLOps" to "Full MLOps automated operations". MLOps, machine learning
operations, is the name for everything on the bottom row of the map. Part 12 compares
the models.

The right level depends on what a wrong or stale prediction costs. A model that
produces a quarterly report can live at level 1 for ever. A model that prices
something every second needs level 4 before it takes real traffic. Level 1 is the one
I would never skip: it is cheap, and every later level is built on it.

## Which one when

| Your situation | Start with |
|---|---|
| New to all of it | Part 2, then straight through with one track |
| You have a question but no data yet | Part 2 (is it feasible?), then Part 3 |
| You have a table and a target that is a number | Parts 4 and 5, then Part 6 |
| You have a table and a yes or no target | Parts 4 and 5, then Part 7 |
| You have a table and no target | Parts 4 and 5, then Part 8 |
| Your scores look too good to be true | Part 4, the leakage section |
| You have a trained model in a notebook | Part 9 (is it really final?), then Part 10 |
| You have a `.pkl` file and a deadline | Part 10 |
| Your model is live and nobody watches it | Part 13 |
| Retraining is a person running a notebook | Part 12 |
| You need to explain a choice of cloud service | Part 3 (data), Part 11 (ML) |

## Mistakes I'd watch for

1. **Starting at the model.** The error ladder above is typical: most of the gain
   was available before any model was fitted. Time spent on framing, the baseline
   and features pays back more than time spent on algorithms.
2. **Treating the pipeline as a line.** If the plan ends at "deploy", there is no
   plan for the day the data changes. Budget for the red loops from the start.
3. **Picking the track from the data, not the decision.** A numeric column does not
   make the problem regression. Ask what action follows the prediction.
4. **Leaving hand-overs undefined.** "The model is done" is not a hand-over. A model
   file, the code that builds its features, the versions it needs and its test score
   is one.
5. **Using ML where a rule or a lookup would do.** It costs more to run and is harder
   to explain. Build the simple thing first and measure the gap.
6. **Judging a model on data from the same period it was trained on.** In the taxi
   data the late rate rises from 7.4% in the training months to 12.9% in the test month.
   Production always comes after training, so evaluation should too.
7. **Skipping straight to the top maturity level.** Automated retraining on top of an
   unreproducible notebook automates the wrong thing. Go up one level at a time.
8. **Learning one cloud's product names in place of the concepts.** Three names in
   the table above changed recently, and one service closed to new customers. Object storage, a warehouse, a
   registry and an endpoint do not.

## Checklist

Before moving on to Part 2, you should be able to say:

- what the pipeline's stages are, in order, and what each one hands to the next;
- why the route is a loop, and what the two feedback paths are;
- which track your problem is on, and which three questions decided it;
- whether your problem needs ML at all, and what the rule or lookup alternative is;
- what "at prediction time" means for your problem, and one column that would be
  leakage;
- which parts you will read and which you will skip;
- which roles exist around you, and which stages nobody currently owns;
- which maturity level your current project is at, and what the next level would
  fix;
- the three questions the taxi data is used to answer, and how the months are split;
- what a baseline is, and why the series measures one before any model.

## Go deeper

- [TLC trip record data](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page):
  the monthly Parquet files, and the
  [data dictionary](https://www.nyc.gov/assets/tlc/downloads/pdf/data_dictionary_trip_records_yellow.pdf)
  that says what each column means. Download one month and open it before Part 3.
- [Rules of Machine Learning](https://developers.google.com/machine-learning/guides/rules-of-ml)
  (Martin Zinkevich, Google): 43 short rules, starting with "don't be afraid to launch
  a product without machine learning". The best single read on the order to do things
  in.
- [Hidden Technical Debt in Machine Learning Systems](https://papers.nips.cc/paper_files/paper/2015/hash/86df7dcfd896fcaf2674f757a2463eba-Abstract.html)
  (Sculley and others, 2015): why the model is a small box in a large system, and what
  the rest of the system costs.
- [MLOps: continuous delivery and automation pipelines in machine learning](https://docs.cloud.google.com/architecture/mlops-continuous-delivery-and-automation-pipelines-in-machine-learning)
  (Google Cloud): the three maturity levels, drawn out stage by stage.
- [AWS Well-Architected Machine Learning Lens](https://docs.aws.amazon.com/wellarchitected/latest/machine-learning-lens/machine-learning-lens.html):
  the same life cycle as a long list of review questions. Useful as an audit, whichever
  cloud you use.
- [Choosing the right estimator](https://scikit-learn.org/stable/machine_learning_map.html)
  (scikit-learn): a decision map from problem type and data size to a first algorithm.
- [ML Atlas: ML System Design](https://yaksh-patel.github.io/ml-guide/#systemdesign)
  and [ML Atlas: MLOps &amp; Deployment](https://yaksh-patel.github.io/ml-guide/#mlops):
  my own notes on the same route, organised by concept instead of by stage.
