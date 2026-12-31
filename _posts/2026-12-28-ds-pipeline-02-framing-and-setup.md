---
title: "Part 2: Framing and setup"
date: 2026-12-28
categories: [ml-systems]
tags: [data-science-pipeline, problem-framing, reproducibility, environments]
series: ds-pipeline
part: 2
series_child: true
read_time: 34
math: true
excerpt: "Turn a business question into a prediction problem, set the bar with baselines, then build a project someone else can run."
---

This part comes before any modelling. You arrive with a question somebody at work
asked, usually a vague one. You leave with two things: a one-page brief that says
exactly what will be predicted, when, for whom and how you'll know it worked; and a
project folder that another person can clone, install and run to get your numbers. The
first half is about the brief, the second half about the folder.

<aside class="in-short" aria-label="In short" markdown="1">

**In short** (April 2024, the validation month; MAE in minutes)

- One guess for every trip misses by 8.68. The route's median misses by 4.97, and by 4.80 with the hour added. No model yet. [Baselines before models](#baselines-before-models)
- If late costs more than early, quote a higher number. The 0.80 quantile cut the cost by 24% while the average miss got a minute worse. [When the two kinds of mistake differ](#when-the-two-kinds-of-mistake-differ)
- More rows helped all the way: 7.08 with 1,000 training rows, 4.10 with 300,000. [Four feasibility checks](#four-feasibility-checks)
- Shuffling the training rows moved one prediction by 8.3 minutes, while the average went only from 4.098 to 4.105. [What reproducible means](#what-reproducible-means)

</aside>

<details class="toc" markdown="1">
<summary>On this page</summary>

* toc
{:toc}

</details>

## Part A: the brief
{: #divider-the-brief .divider}

## From a question to a prediction

The example for the whole series is New York's yellow taxis. Suppose the question
arrives like this: "Passengers keep complaining that our arrival times are wrong. Can
we use machine learning?"

That is a complaint and a suggested tool. It can't be modelled yet. Six blanks have to
be filled in first, and I would write the answers down before opening a notebook.

| Blank | The question to answer | Taxi answer |
|---|---|---|
| Unit of prediction | What is one row? | One trip |
| Prediction moment | When exactly is the prediction made, and what is known then? | At pickup, once the destination is entered |
| Target | What number or label are we predicting, defined so that two people would compute the same value? | Minutes from pickup to drop-off |
| Horizon | How far ahead does the prediction look, and when does the truth arrive? | The length of the trip, so usually under an hour |
| Action | What does somebody do differently because of it? | The app shows an arrival time |
| Cost of errors | What does each kind of mistake cost, and are the kinds equal? | Quoting too few minutes hurts more than quoting too many |

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds02-moment.html %}</div>
  <figcaption>One prediction laid out in time. The pickup line decides which columns the model may use.</figcaption>
</figure>

**The prediction moment** does the most work. The taxi table holds the distance driven,
the fare, the tolls and the tip, and all of them relate strongly to how long the trip
took. None of them exists at pickup. A model that uses them has seen the answer, which
is called **leakage**, and it will look superb until the day it goes live. Fixing the
moment first turns "which columns are allowed?" into a question with a definite answer.
Of the 21 candidate columns I looked at in the shared code, 11 are known at pickup and
10 are not. [Part 4]({{ '/blog/2026/12/28/ds-pipeline-04-eda-preprocessing/' | relative_url }})
shows what leakage does to a score.

**The unit** sounds trivial and often isn't. For customer churn, is a row a customer, a
subscription, or a customer in a given month? Choose the thing the action applies to. If
the retention team phones customers once a month, the row is a customer-month.

**The horizon** decides how quickly you can learn. A taxi trip tells you the truth within
the hour. "Will this customer leave in the next 90 days?" takes 90 days per answer, so
the most recent 90 days of customers have no label yet and can't be used for training.

**The action** is the test of whether the project should exist. If the prediction were
perfect, what would change? When nobody can say, stop. A dashboard, a rule or a
conversation may be the better answer.
[Part 1]({{ '/blog/2026/12/28/ds-pipeline-01-the-map/' | relative_url }}) has a section on
when not to use machine learning.

## Defining the target

The target is code as much as it is words, and small choices change it. "Is this trip
late?" has no meaning until you say late compared with what. The series uses this
definition: a trip is late if it takes more than 10 minutes longer than the route's usual
time, where "usual" is the median duration of that pair of zones in the training months.

Three things in that sentence had to be decided:

- **Compared with what.** A fixed limit, say 30 minutes, would mark every airport run as
  late and no short trip ever.
- **Learned from where.** "Usual" comes from training data only. If it were computed on
  all the data, each trip would help set the standard it is judged by.
- **How much.** Ten minutes is a choice about what a passenger notices. It should come
  from the person who owns the problem. It also sets how rare the event is: 7.4% of
  training trips are late by this rule, 10.1% in April and 12.9% in May. With a limit of
  five minutes the classification problem would be a different one.

Before going further, check four things about any target:

1. **It can be computed** from data you already hold, for enough past cases.
2. **It measures what you care about.** Often it's a stand-in (a **proxy**). Clicks stand
   in for interest; arrests stand in for crime. A model learns the proxy, faults included.
3. **It isn't shaped by the old decision.** If only approved applicants have an outcome,
   the data says nothing about the people who were turned down. This is called
   **selection bias**.
4. **It is stable.** If a team redefined "resolved ticket" last June, you have two targets
   in one column.

The same question can often be framed as different problem types. "How many minutes?" is
regression. "Will it be late?" is classification. "Which of these ten routes will be
slowest?" is ranking. Pick the one whose output feeds the action most directly. If the
app shows a number, predict the number.

## Three kinds of measure

People say "the metric" as if there were one. A project needs three kinds, and they
belong to different people.

| Kind, and what it tells you | Taxi example | When you see it |
|---|---|---|
| **Success metric.** Did the business problem get better? | Complaints about arrival times per 1,000 trips | After release, weeks later |
| **Model metric.** Is this model better than that one? | Mean absolute error (MAE) in minutes, on a held-out month | Today, on your laptop |
| **Guardrail.** Did we break something else? | Quotes not wildly inflated; answer within 200 ms; no borough served much worse | Before and after release |

**Mean absolute error** is the average size of the miss, ignoring its direction. An MAE
of 4 means the quote is off by four minutes on average.

The model metric is a stand-in for the success metric, and the link between them is an
assumption. Write it down: "we believe a smaller error leads to fewer complaints." It may
turn out false. Passengers may care only about the times when the quote was badly short,
in which case the average hides what matters. The only real test of the link is a
controlled release, where some passengers get the new quote and some the old
([ML Atlas: A/B testing](https://yaksh-patel.github.io/ml-guide/#abtest)).

Guardrails are limits, not targets. You don't try to improve them; you refuse to ship if
one is broken. The numbers in the table are examples, to be set with whoever owns the
product.

The metrics themselves, with formulas, are in
[Part 6]({{ '/blog/2026/12/28/ds-pipeline-06-regression/' | relative_url }}) for regression,
[Part 7]({{ '/blog/2026/12/28/ds-pipeline-07-classification/' | relative_url }}) for
classification and [Part 8]({{ '/blog/2026/12/28/ds-pipeline-08-unsupervised/' | relative_url }})
for unsupervised work. At this stage you need just one of them, named, with a reason.

## Baselines before models

A **baseline** is the score you get with no machine learning, or almost none. Without it,
"our error is 4 minutes" means nothing. Compute a few, from laziest to cleverest.

This is the function I used. It looks up a quantile of past durations for a group of
trips, and falls back to a broader group when there are fewer than five trips to learn
from. The median is the 0.5 quantile: half of past trips were shorter, half longer.

```python
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error
from taxi.data import splits

PICKUP = ["PULocationID"]
ROUTE = ["PULocationID", "DOLocationID"]
Y = "duration_min"

def lookup(train, data, levels, q=0.5):
    """A quantile of the training durations per group.
    Groups with under 5 trips use the next level."""
    out = pd.Series(np.nan, index=data.index)
    for keys in levels:
        g = train.groupby(keys)[Y]
        table = g.quantile(q)[g.size() >= 5].rename("q")
        out = out.fillna(data.join(table, on=keys)["q"])
    return out.fillna(train[Y].quantile(q))

train, valid, _ = splits()   # Jan-Mar 2024, Apr 2024, and May, untouched
guess = lookup(train, valid, [[*ROUTE, "hour"], ROUTE, PICKUP])
print(round(mean_absolute_error(valid[Y], guess), 2))   # 4.8
```

`splits()` comes from the shared code for the series: 300,000 cleaned trips from January
to March 2024 for training, 100,000 from April for validation, and 100,000 from May kept
for the final test. Here are the baselines, learned on the training months and scored on
April:

| Baseline | MAE (minutes) | RMSE (minutes) |
|---|---:|---:|
| Overall mean | 8.91 | 13.12 |
| Overall median | 8.68 | 13.79 |
| Median by hour of day | 8.64 | 13.71 |
| Median by pickup zone | 7.48 | 11.44 |
| Median by route | 4.97 | 8.52 |
| Median by route and hour | 4.80 | 8.29 |

**RMSE** is root mean squared error, which punishes big misses more. The first two rows
show why the metric has to come first. The mean wins on RMSE and the median wins on MAE,
because each is the best constant for its own metric. Choosing the metric chooses the
winner.

The table also says where the signal is. Hour of day alone is nearly worthless. The route
alone removes over 40% of the error. A lookup table that any database can hold gets to
4.97 minutes, or 4.80 with the hour added.

The tuned model later in the series reaches 3.90 on the same month. So the honest claim
for machine learning here is "0.9 minutes better than a good lookup table". The claim
"4.8 minutes better than a guess" is also true, and misleading. Whether 0.9 minutes is
worth a service, monitoring and somebody on call is a business decision, and now it can
be made with a number.

Baselines for other kinds of problem:

- **Classification.** Always predict the common class. On the April trips, "never late"
  is right 89.9% of the time and catches no late trip at all. That is why accuracy is a
  poor choice when one class is rare.
- **Time series.** Predict the last value, or the value from the same day last week. The
  second is surprisingly hard to beat.
- **Text and images.** Word counts with logistic regression, or a pretrained model with no
  extra training.
- **Clustering.** Whatever grouping people already use, such as borough.
- **Anything with a system in place.** The current process is the baseline that matters
  most. Get its past predictions if they were stored.

## When the two kinds of mistake differ

MAE treats a minute early and a minute late as equals. A passenger with a train to catch
doesn't. Suppose, as an example, we agree that each minute of being late costs 3 and each
minute of waiting around costs 1. Then the median is no longer the right thing to quote.

There is a neat result for this. If under-quoting costs $$c_u$$ per minute and
over-quoting costs $$c_o$$, the quote with the lowest expected cost is the quantile

$$
q^* = \frac{c_u}{c_u + c_o} = \frac{3}{3 + 1} = 0.75
$$

In words: quote a time that three quarters of past trips on this route would have beaten.
I tried every quantile from 0.30 to 0.90 in steps of 0.05, with the same lookup.

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds02-cost.html %}</div>
  <figcaption>Thirteen versions of the route lookup, scored on April 2024. The smallest error and the lowest cost are different quotes.</figcaption>
</figure>

| Quote | MAE (minutes) | Cost per trip (example units) | Trips more than 5 minutes late |
|---|---:|---:|---:|
| Route median (0.50) | 4.97 | 11.98 | 21.9% |
| Best MAE (0.55) | 4.93 | 11.26 | 19.7% |
| Textbook answer (0.75) | 5.54 | 9.33 | 11.7% |
| Lowest cost (0.80) | 6.00 | 9.16 | 9.5% |

Two lessons here. First, the quote with the best MAE is not the one the business wants.
Moving from 0.50 to 0.80 makes the average error a minute worse, cuts the cost by 24% and
more than halves the badly late trips. Someone comparing models on MAE alone would have
thrown it away.

### Why the textbook quantile still cost more

Second, theory missed by a step, and the reason is useful. The formula is exact for the
true spread of durations on a route. A lookup table only has an estimate of it, made from
past trips. The 0.75 quantile should leave 25% of trips running over. In April, 30.7% did.
Two separate things caused that, and I measured each (`parts/part02_baselines.py`).

**Thin history.** To take the calendar out of it, I quoted every training trip from the
other four fifths of the same three months. Nothing can have drifted there, and still
27.2% ran over, with the lowest cost at 0.78. The table shows where the excess comes from.

| Route's history in training | Ran over the 0.75 quote: same months | Ran over: April |
|---|---:|---:|
| 100 trips or more | 25.2% | 29.0% |
| 5 to 99 trips | 27.9% | 30.4% |
| Under 5 trips (pickup-zone fallback) | 56.2% | 55.4% |
| All trips | 27.2% | 30.7% |

On well-travelled routes the formula holds almost exactly. A quantile estimated from a
handful of trips is noisy, and under an uneven cost a noisy quote loses more when it lands
low than it gains when it lands high. Routes with under five trips fall back to the
pickup zone's figure, which ignores how far the trip is going, and those quotes are short
more often than not. They are 4% to 5% of trips and a large part of the miss.

**Drift.** April was slower than the months the table was learned from: the median trip
took 11.7 minutes in January, 12.1 in February, 12.6 in March and 13.0 in April. Even on
routes with 100 or more past trips, 29.0% of April trips ran over. **Drift** is the world
moving away from the training data, and it turned up before any model existed.
[Part 13]({{ '/blog/2026/12/28/ds-pipeline-13-monitoring/' | relative_url }}) is about
catching it in production.

Together they move the best quote from 0.75 to about 0.8: on a finer grid, in steps of
0.01, April's lowest cost is at 0.81. The general lesson is that a formula for the best
quantile tells you where to aim, and held-out data tells you where you landed. Check the
share that actually runs over, and expect to add a margin.

I chose the best quantile by looking at April, so April's figure for it is slightly
flattering. A clean estimate would need the test month. For the same reason I wouldn't
report the lowest point of the curve as what to expect.

You don't need exact costs. "Late is about three times as bad" is enough to change the
answer, and most people can give you a ratio when they can't give you an amount.

## Four feasibility checks

Before promising anything, spend a day finding out whether the data can support it. All
four checks below ran in about ten seconds on a laptop
(`parts/part02_feasibility.py`).

**1. Is there history behind the things you predict for?** The training months contain
11,158 different routes, and only 4,181 of them have five or more trips. That looks bad
until you weigh it by traffic: 95.3% of April trips are on a route with five or more past
trips, and 1.9% are on a route never seen in training. Rare routes need a fallback, but
the bulk of the problem is well covered. Always count both ways, by group and by row.

**2. Do the columns exist at the prediction moment, and are they filled in?** Of the 11
columns known at pickup, only `passenger_count` has gaps, 6.7% in training. "In the
table" and "known at the moment" are separate questions. A table is usually filled in
over time, and it shows you the finished row.

**3. How much of the variation can be explained at all?** Two cabs leaving the same zone
for the same zone in the same hour still take different times. I measured that on all the
April trips, taking every route, date and hour with at least 10 trips. That gave 814,527
trips, averaging 12.0 minutes. Around the route's own April median, the average gap is
3.61 minutes. Around the median for that exact date and hour, it's still 2.78.

So on these busy, short routes, knowing the exact date and hour, with whatever traffic
they brought, removes less than a quarter of the error. The rest comes from the driver, the lights and
the exact street corner. This isn't a strict floor: the medians are computed from the same
trips they are scored on, and busy routes are easier than average. But it tells you that
an error of one minute isn't coming, and that whoever is hoping for it should hear so now.

**4. Would more data help?** Train one untuned model on growing samples and score each on
the same validation month:

| Training rows | Validation MAE (minutes) |
|---:|---:|
| 1,000 | 7.08 |
| 3,000 | 6.26 |
| 10,000 | 5.41 |
| 30,000 | 4.76 |
| 100,000 | 4.31 |
| 300,000 | 4.10 |

This is a **learning curve**. With 10,000 rows the model loses to the route median
(4.97), though that median had all 300,000 rows to learn from. It needs tens of thousands before it earns its place. And it's still improving at
300,000: tripling the rows from 100,000 took off 0.22 minutes, about what tuning buys
later in the series (4.10 to 3.90). So more rows are worth asking for, and they cost less
effort than most modelling ideas. If the curve had been flat, more rows of the same kind
would buy little, and new columns would be the place to look.

For small data, repeat each size with several samples, because one draw is noisy. For
rare events, count the events and not the rows: a million rows with 80 frauds is a small
dataset.

Some checks aren't numerical. Are you allowed to use this data for this purpose? Who owns
it, and will the feed still exist next year? Could the prediction treat a group of people
unfairly? Raise these now, when changing direction costs nothing
([ML Atlas: Responsible AI](https://yaksh-patel.github.io/ml-guide/#responsibleai)).

## The one-page brief

Put the answers on one page and get the person who asked to agree to it. Copy this:

```markdown
# Project brief: <name>            Owner:        Date:

**Problem.** What hurts, for whom, how often. One or two sentences.
**Action.** Who does what differently because of the prediction.

**Prediction**
- One row is:
- Predicted at (moment):
- Target, exactly:
- Truth arrives after:

**Measures**
- Success metric and today's value:
- Model metric, and why this one:
- Guardrails (limits that block a release):
- Cost of errors: a ___ mistake is about ___ times worse than a ___ one

**The bar**
- Current process scores:
- Best simple rule scores:
- Worth shipping if we reach:

**Data.** Sources, owners, period, permission, known gaps.
**Limits.** Speed, how often it runs, privacy, explanation needed.
**Out of scope.**
**Stop if.** The result, by a date, that ends the project.
```

For the taxi example, three of the lines would read: *predicted at:* pickup, when the
destination is entered; *best simple rule scores:* 4.80 minutes MAE on April 2024;
*worth shipping if we reach:* 4.3 or better on April, with no borough worse than today.

The last line, **Stop if**, is the one people leave out. Agree it at the start, before
anyone is attached to the model.

## Part B: the project folder
{: #divider-the-project-folder .divider}

## Git, the parts that matter

The rest of this post is the folder. It starts with **Git**, which records every version
of your files so that you can go back, compare, and work alongside others. A copy on a
server such as GitHub is called the **remote**. A **commit** is one saved step. A
**branch** is a line of work kept apart from the main one until it is ready.

A daily loop of standard commands that covers most needs (shown here as an example, not
run for this post):

```bash
git switch -c baseline-table      # a new branch for one piece of work
git status                        # what changed?
git diff                          # read it before saving it
git add parts/part02_baselines.py # name files, rather than "git add ."
git commit -m "Add route and hour baselines"
git push -u origin baseline-table # then open a pull request
```

A **pull request** asks for the branch to be merged, and gives a colleague and the
automated checks a chance to object
([Part 12]({{ '/blog/2026/12/28/ds-pipeline-12-cicd/' | relative_url }})). Keep branches
short, a day or two, and keep the main branch always runnable. Working alone, branches
are still handy for experiments you may throw away.

### What never goes in

`.gitignore` lists what Git should leave alone. This is from the companion project,
slightly shortened:

```text
.venv/
data/
mlruns/
artifacts/
__pycache__/
.pytest_cache/
.ruff_cache/
.DS_Store
.env
```

- **Secrets**: passwords, API keys, tokens, cloud credentials. Everyone who can read the
  repository can read its whole history.
- **Raw data**, above all anything personal. Git keeps every version of every file for ever.
- **Things a command can rebuild**: environments, caches, trained models.

If a secret does get in, deleting it in a new commit does nothing, since the old commit
still holds it. **Revoke it first**, so it no longer works. Only then think about cleaning
the history, which [GitHub's guide](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository)
says is often unnecessary once the secret is dead. GitHub's
[push protection](https://docs.github.com/en/code-security/concepts/secret-security/push-protection)
blocks many recognisable keys from reaching public repositories, and is on by default for
users. Treat it as the airbag, not the brakes.

`.gitignore` also doesn't touch files Git already tracks. If `data/` was committed before
you added the line, run `git rm -r --cached data/` as well.

### Large files

GitHub warns at 50 MiB a file and [blocks anything over 100 MiB](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github).
The seven monthly taxi files are 50 to 63 MB each, about 400 MB together. They would get
through, and the repository would be slow to clone for the rest of its life. Three better places:

- **Can be downloaded again:** commit the download script and a fingerprint of each file.
  That's what this project does.
- **Yours, and it changes:** object storage (S3, Google Cloud Storage, Azure Blob) with a
  data versioning tool such as DVC. See
  [Part 3]({{ '/blog/2026/12/28/ds-pipeline-03-raw-data/' | relative_url }}).
- **A few big files that belong with the code:** [Git LFS](https://git-lfs.com/), which
  keeps a small pointer in Git and the file elsewhere.

## Environments and lockfiles

A **virtual environment** is a private folder of Python packages for one project. Without
one, upgrading pandas for project A breaks project B.

It takes two files to describe an environment properly, and people often mix them up:

- **What you asked for.** A short list, written by hand: `pandas`, `lightgbm`. Here it is
  `requirements.in`, with 33 names.
- **What you got.** The **lockfile**: every package, including the ones your packages
  need, at an exact version, with a hash of each download. For those 33 names it lists
  136 packages. A tool writes it; you never edit it.

Commit both. With [uv](https://docs.astral.sh/uv/getting-started/installation/), a fast
Python package manager, the steps are:

```bash
uv venv --python 3.13      # makes .venv; uv itself lives outside it

# ask -> lock, for every operating system
uv pip compile requirements.in --universal --python-version 3.13 \
    --generate-hashes -o requirements.txt
# lock -> install exactly that
uv pip sync requirements.txt
# then add your own package, with no further resolving
uv pip install --no-deps -e .
```

`--universal` is there because a plain lock made on a Mac lists only what a Mac needs.
Linux needs a few more, such as `nvidia-nccl-cu13`, which the lockfile marks
`sys_platform == 'linux'`. With hash checking on, an install refuses any package the file
doesn't list, so a Mac-only lock fails on Linux, which is where the automated checks and
the container image run. Of the 136 packages, 131 apply on my Mac and five are for Linux
or Windows only. I have checked that the file resolves for Linux with a dry run, and have
not done a real Linux install from it.

Does the lock matter in practice? The environment behind this series was first installed
from `requirements.in` with plain `pip`. The same day I asked uv to resolve the same list
from scratch. Three packages came out at different versions, and one of them,
`python-dateutil`, was a whole major version apart (2.9.0 against 4.0.0). It was the same
list on the same laptop on the same day. A list of names is a wish. The lockfile is the
record, so the one committed in the repository pins the versions that produced the
numbers in these posts.

You can check any environment against its lock:

```python
import re
from importlib.metadata import distributions
from pathlib import Path

def norm(name):
    return re.sub(r"[-_.]+", "-", name).lower()

text = Path("requirements.txt").read_text()
locked = dict(re.findall(r"^([\w.-]+)==([^\s;\\]+)", text, flags=re.MULTILINE))
locked = {norm(k): v for k, v in locked.items()}
here = {norm(d.metadata["Name"]): d.version for d in distributions()}
print({k: (v, here[k]) for k, v in locked.items() if here.get(k, v) != v})
```

Against the committed lockfile this prints an empty dictionary. Against the fresh resolve
it printed the three differences. (The short version above skips packages that aren't
installed, which is right for the ones meant for another operating system; the script in
the repository reads those markers properly.)

Run `uv pip sync` with `--dry-run` first on an environment you care about. It makes the
environment match the file *exactly*, which includes removing what the file doesn't
mention. On this project the dry run offered to uninstall the project's own package,
because the lockfile doesn't list it. That's why the last line of the setup puts it
back.

### Which tool

| Tool | You write → it locks to | Good when |
|---|---|---|
| venv + [pip-tools](https://pip-tools.pypa.io/en/stable/) | `requirements.in` → `requirements.txt` | You want plain, standard files that work anywhere |
| [uv](https://docs.astral.sh/uv/) | `pyproject.toml` → `uv.lock`, one file for all operating systems | New projects; it also does the job of pip-tools, as above |
| [Poetry](https://python-poetry.org/docs/basic-usage/) | `pyproject.toml` → `poetry.lock` | The team already uses it, or you publish libraries |
| [conda](https://docs.conda.io/projects/conda/en/stable/user-guide/tasks/manage-environments.html) | `environment.yml` → `conda-lock.yaml`, built in from conda 26.5 | You need non-Python libraries: CUDA, GDAL, R |

uv and conda will also install Python itself. With venv and pip-tools you bring your own,
and Poetry by default uses the one it finds.

My default for a new project is uv in project mode. I tried these on a small test project:

```bash
uv init --bare demo-project && cd demo-project
# edits pyproject.toml, updates uv.lock, installs
uv add pydantic-settings
# runs inside the environment, and fails if the lock is stale
uv run --locked python -c "import pydantic_settings"
# writes out the standard lock format
uv export --format pylock.toml
```

`pylock.toml` is the tool-neutral lock format defined by
[PEP 751](https://packaging.python.org/en/latest/specifications/pylock-toml/). Tools still
keep their own formats, and can export this one.

Two cautions. If you use conda, install as much as you can with conda first and pip last;
going back and forth is how environments break. And the conda tool is free, but Anaconda's
own package repository, which is the default channel in its installers, is not free for
everyone. Its [terms of service](https://www.anaconda.com/legal/terms/terms-of-service)
(the version dated 15 July 2025) ask for a paid plan when it is used on behalf of an
organisation with more than 200 employees or contractors, with exceptions for eligible
academic and non-profit bodies. Read the current terms for your case, or use the
community-run `conda-forge` channel, which they don't cover.

Whichever you choose, pin the Python version too, and update the lock on purpose: a
regular date, one pull request, tests run. A lock nobody ever refreshes collects security holes.

## A layout that survives

The most useful structural decision is to split code you *import* from code you *run*.
This is the companion project's real layout, trimmed. The full scripts for every part are in
[the repository](https://github.com/Yaksh-Patel/ds-pipeline-nyc-taxi) as `parts/partNN_*.py`.

```text
ds-pipeline-nyc-taxi/
├── README.md             how to run it, from a clean machine
├── pyproject.toml        the package, plus settings for ruff and pytest
├── requirements.in       what we asked for
├── requirements.txt      the lockfile
├── src/taxi/             code that gets imported
│   ├── download.py       fetch the raw files
│   ├── data.py           clean, sample, split by month
│   ├── features.py       features fitted on training data only
│   └── model.py          the final model and its parameters
├── parts/                scripts that get run, one or more per post
├── tests/                tests of the above
├── service/              the prediction API (Part 10)
├── results/              small JSON files: every number quoted
├── data/                 raw/ and processed/       (not in Git)
└── artifacts/            trained models            (not in Git)
```

Why `src/taxi` and not loose files? Because `pyproject.toml` makes `taxi` an installable
package:

```toml
[project]
name = "taxi"
version = "0.1.0"
requires-python = ">=3.11"

[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[tool.setuptools.packages.find]
where = ["src"]
```

After `pip install -e .` (the `-e` means "editable", so changes to the source take effect
without reinstalling), `from taxi.data import splits` works in a notebook, a test, a
script or a service, from any folder. There is no `sys.path` patching and no second copy
of the cleaning code. When training and serving import the *same* function, they can't
drift apart. That failure is common enough to have a name, **training/serving skew**.

Three rules keep the folder tidy:

- `data/raw` is read-only. You never edit a raw file. You write code that makes a new one.
- Anything used twice moves from the notebook or script into `src/`.
- `results/` holds numbers written by code, so that a figure in a report can be traced to
  the script that made it. The measurements in this post are in `results/part02.json`.

[Cookiecutter Data Science](https://cookiecutter-data-science.drivendata.org/) gives you
a similar layout ready made. For a two-day analysis, a notebook, a lockfile and a README
are enough. Add folders when something hurts.

## Settings and secrets

**Settings** are the values that change between your laptop and production: paths, sizes,
log levels, addresses. **Secrets** are the settings that would hurt you if they leaked.
Neither should be typed into the code. Read them from the environment, through one typed
object that checks them at start-up:

```python
from pathlib import Path
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="TAXI_", env_file=".env", extra="ignore")

    data_dir: Path = Path("data")
    model_path: Path = Path("artifacts/duration_model.joblib")
    sample_per_month: int = Field(default=100_000, gt=0)
    log_level: str = "INFO"
    db_password: SecretStr   # no default: starting without it is an error

settings = Settings()        # TAXI_DB_PASSWORD must be set, or this raises
```

An environment variable such as `TAXI_SAMPLE_PER_MONTH=5000` wins over the `.env` file,
which wins over the default. When I ran it with nothing set, it stopped with
`db_password: Field required`. With the sample size set to `lots`, it stopped with "Input
should be a valid integer". Printing the settings shows
`db_password=SecretStr('**********')`, so a stray log line doesn't give the password away.
You have to call `settings.db_password.get_secret_value()` to see it.

Failing at start-up is the point. The alternative is failing three hours into a job.

A `.env` file is fine on your own laptop. Keep it out of Git, and commit a `.env.example`
with the names and no values, so that newcomers know what to fill in. On shared machines
and in production, secrets belong in a **secret manager**: a service that stores them
encrypted, controls who may read each one, and records who did.

| | AWS | Google Cloud | Azure |
|---|---|---|---|
| Service | [Secrets Manager](https://docs.aws.amazon.com/secretsmanager/latest/userguide/intro.html) | [Secret Manager](https://docs.cloud.google.com/secret-manager/docs/overview) | [Key Vault](https://learn.microsoft.com/en-us/azure/key-vault/general/overview) |
| Who may read is set by | IAM policy on the secret or role | IAM role on the secret | Azure RBAC role on the vault |

IAM is identity and access management, the cloud's system of who may do what; RBAC is
role-based access control, the same idea in Azure. The
[pydantic-settings docs](https://pydantic.dev/docs/validation/latest/concepts/pydantic_settings/)
describe a ready-made source for each of the three, so the same `Settings` class can read
from `.env` on a laptop and from the secret manager in the cloud. I haven't run the cloud
versions here.

Better than a well-kept secret is no secret. Cloud machines can be given an identity with
permissions attached, so no key exists to leak. Prefer that whenever it is offered.

Model hyperparameters aren't deployment settings. They define the model, so they belong
in version control with it. Here they sit in `model.py` as `FINAL_PARAMS`.

## What reproducible means

Someone else runs your project and gets your number. For that, five things must match: the
code, the packages, the data, the settings and the sources of randomness. Each needs its
own pin.

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds02-fence.html %}</div>
  <figcaption>What goes in Git, and what rebuilds the rest. Secrets are the exception: nothing in the repository can recreate them.</figcaption>
</figure>

**Seeds.** A seed fixes a random number generator's starting point, so it gives the same
sequence each time. Use one constant, pass it explicitly to everything that takes a
`random_state`, and in NumPy create a generator and hand it around:

```python
import numpy as np

SEED = 42
rng = np.random.default_rng(SEED)
sample = rng.choice(1_000, size=5, replace=False)
```

This is safer than the old global `np.random.seed`, which any library you import can
disturb without telling you.

I tested how far that goes with the series' LightGBM model (gradient-boosted trees),
always scoring on April. The first two rows use the tuned settings on 50,000 training
rows; the third uses default settings on all 300,000.

| What changed | Trained on | Largest change in one prediction | April MAE (min) |
|---|---|---:|---|
| Nothing: same seed, run twice | 50,000 trips, tuned settings | 0 | the same |
| Two threads, then one | 50,000 trips, tuned settings | 0 | the same |
| Same 300,000 training rows, shuffled | 300,000 trips, default settings | 8.3 minutes | 4.098 became 4.105 |

The third row deserves attention. The data were identical apart from the row order and
the seed was the same, yet one trip's prediction moved by over eight minutes.

Keep that figure in proportion. It is the worst of 100,000 predictions. The typical
(median) prediction moved by 0.15 minutes, one in twenty moved by more than a minute, and
41 moved by more than five. The score hardly noticed: across four different shuffles the
MAE came out between 4.099 and 4.106, against 4.098 unshuffled, and the largest single
change ranged from 7.9 to 10.1 minutes. So the model is no better or worse. It is a
different model that scores the same, and anyone comparing two runs trip by trip would
see differences that no change to the code or data explains.

The cause is how LightGBM prepares the data. Before growing any trees it cuts each
feature into bins, and it chooses the cut points from a random sample of 200,000 rows
([`bin_construct_sample_cnt`](https://lightgbm.readthedocs.io/en/latest/Parameters.html)).
The sample is drawn by row position, so the same positions hold different trips once the
rows are shuffled. I tested that explanation three ways:

- Letting it use every row (`bin_construct_sample_cnt=300000`) brought the difference
  between ordered and shuffled data to exactly zero.
- Keeping the row order and changing only the seed of that sample (`data_random_seed`)
  brought it back: a largest change of 9.8 minutes, and an MAE of 4.106.
- With 150,000 rows, fewer than the sample size, shuffling changed nothing.

A SQL query without `ORDER BY` may return rows in a different order every time. So
"same query, same seed" is no guarantee. Sort by a unique key before you sample or train,
or save the training table once and read it back. The zeros in the first two rows are for
this model on this laptop, too, and not a promise. LightGBM's documentation offers a
[`deterministic` option](https://lightgbm.readthedocs.io/en/latest/Parameters.html) for
stable results across thread counts, at some cost in speed. It promises that only for
the same data and parameters, and it did not help here: with it switched on, the shuffle
moved the predictions exactly as before.

**Seeds also measure luck.** With 50,000 training rows and four different seeds, the MAE
ran from 4.269 to 4.284. So a gain of 0.01 minutes from some new idea, on that setup,
could be nothing but the seed. Don't choose the best seed. Report the spread.

**Data.** Record a fingerprint of each input file. A **hash** is a short code computed from
the contents, and changing one byte changes it completely:

```python
import hashlib
from taxi.data import RAW

path = RAW / "yellow_tripdata_2024-01.parquet"
with path.open("rb") as f:
    digest = hashlib.file_digest(f, "sha256").hexdigest()
print(digest[:16])   # c4d59da7bbc8abae
```

Publishers do revise files. Without the hash you'd see only that your numbers moved.
With it, you know why. If the source is a database table, save a dated extract.

**The limits.** Exact equality across machines is often out of reach. Floating-point sums
depend on the order of adding, and graphics cards add in whatever order finishes first.
[PyTorch's documentation](https://docs.pytorch.org/docs/stable/notes/randomness.html) says
outright that completely reproducible results aren't guaranteed across releases or
platforms, or between CPU and GPU. So choose your standard: bit-for-bit on the same
machine and lockfile, and "same to two decimals, same conclusion" elsewhere.

## Notebooks, used well

Notebooks are the best tool there is for looking at data, and a poor one for running a
business process. The trouble is hidden state. Cells can be run in any order, and a
variable from a deleted cell lives on until the kernel restarts. The page in front of you
may show results that its code can't produce.

- **Restart and run all** before you share or trust anything.
- **One notebook, one question**, with the question and the answer written at the top.
- **Import from `src/`.** When a cell is copied a second time, make it a function there.
  Put `%load_ext autoreload` and `%autoreload 2` in the first cell so that edits are picked
  up.
- **Strip the outputs before committing**, with
  [nbstripout](https://github.com/kynan/nbstripout). Outputs bloat the history, make
  changes unreadable, and can hold rows of personal data.
- **To review notebooks as text**, [Jupytext](https://jupytext.readthedocs.io/en/latest/)
  pairs each one with a plain `.py` file. **To run one on a schedule with parameters**,
  there is [papermill](https://papermill.readthedocs.io/en/latest/), but by then a script
  is usually the better answer.

## Small tools for code quality

Three cheap ones, in the order I'd add them.

**A linter and formatter.** [Ruff](https://docs.astral.sh/ruff/) does both. The linter
finds unused imports, shadowed names and likely bugs; the formatter ends arguments about
layout. Run `ruff check .` and `ruff format .`.

**Type hints** on functions in `src/`. `def cost(actual: pd.Series, quoted: pd.Series) -> float`
tells the reader, the editor and a checker such as
[mypy](https://mypy.readthedocs.io/en/stable/) what goes in and comes out. In a notebook,
don't bother.

**pre-commit**, which runs such checks on every commit, before a mistake is recorded. This
goes in `.pre-commit-config.yaml`:

```yaml
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v6.0.0
    hooks:
      - id: check-added-large-files
        args: [--maxkb=1000]
      - id: detect-private-key
      - id: check-yaml
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.17.8
    hooks:
      - id: ruff-check
      - id: ruff-format
  - repo: https://github.com/kynan/nbstripout
    rev: 0.9.2
    hooks:
      - id: nbstripout
```

Then `pre-commit install`, once per clone. I checked that this file is valid and that the
hook names exist, but haven't run the hooks here; it follows
[the pre-commit docs](https://pre-commit.com/).

`detect-private-key` only spots private key files. For passwords and tokens add a proper
scanner such as [Gitleaks](https://github.com/gitleaks/gitleaks).

Tests matter more than all three. They get their own treatment in
[Part 12]({{ '/blog/2026/12/28/ds-pipeline-12-cicd/' | relative_url }}). One is enough to
begin with: a test that loads a small sample and checks that the features come out right.

## Containers for development

A lockfile pins Python packages. It doesn't pin the operating system, the compiler or
system libraries. A **container** does: it packages a small Linux system with everything
installed, and runs the same on any machine that has Docker.
[Part 10]({{ '/blog/2026/12/28/ds-pipeline-10-packaging/' | relative_url }}) explains them
from zero.

A **dev container** is one you work *inside*. Your editor opens the project in it, so a new
colleague gets the full setup with one click. Its settings file is
`.devcontainer/devcontainer.json`:

```json
{
  "name": "taxi",
  "image": "mcr.microsoft.com/devcontainers/python:3.13",
  "postCreateCommand": "bash .devcontainer/setup.sh",
  "customizations": {
    "vscode": { "extensions": ["ms-python.python", "charliermarsh.ruff"] }
  }
}
```

`setup.sh` holds the two install lines: `pip install -r requirements.txt`, then
`pip install --no-deps -e .`. I haven't run this one here; it follows the [dev container docs](https://containers.dev/).
It's worth the trouble when several people share a project, when system libraries are
involved, or when laptops run different systems. Alone, on pure Python, a lockfile will do.

## Where to work

Begin on your laptop unless something stops you. Work out what stops you first, because
the usual reasons need different answers.

- **Memory.** A Parquet file takes several times its size once loaded into pandas. Before
  renting a machine, load only the columns you need, sample, or let DuckDB do the heavy
  part on disk (Part 3). This series reads monthly files of about 3 to 3.7 million rows on
  a 16 GB laptop, and keeps 100,000 from each.
- **Time.** Table-shaped data trains well on ordinary processors. Graphics cards (GPUs) pay
  off for deep learning, meaning images, text and audio.
- **The data may not leave.** If company rules keep the data in the cloud, work there from
  day one, whatever its size.

| Cloud | Managed notebooks | Switching off when idle |
|---|---|---|
| AWS (Amazon SageMaker AI) | [SageMaker Studio](https://docs.aws.amazon.com/sagemaker/latest/dg/studio-updated.html), with JupyterLab and Code Editor | Set for each app type, [by domain or user](https://docs.aws.amazon.com/sagemaker/latest/dg/studio-updated-idle-shutdown.html) |
| Google Cloud (Gemini Enterprise Agent Platform, formerly Vertex AI) | [Colab Enterprise](https://docs.cloud.google.com/colab/docs/introduction) and [Workbench](https://docs.cloud.google.com/gemini-enterprise-agent-platform/notebooks/workbench/introduction) | On by default, adjustable |
| Azure (Azure Machine Learning) | [Compute instance](https://learn.microsoft.com/en-us/azure/machine-learning/concept-compute-instance), with JupyterLab and VS Code | Idle shutdown or a start and stop schedule |

Names are as of December 2026. Google renamed Vertex AI in 2026, so older tutorials use the
old name for the same things.

Whichever you use, turn on idle shutdown first, because a forgotten notebook machine
charges by the hour all weekend. Keep the code in Git, since the machine's disk isn't a
backup. And develop on a small sample on a small machine, then send the full run as a job to a big
one, which stops when it finishes.
[Part 11]({{ '/blog/2026/12/28/ds-pipeline-11-cloud-deployment/' | relative_url }}) covers
the rest of the cloud.

## Wrapping up
{: #divider-wrapping-up .divider}

## Which one when

| Your situation | What I'd set up |
|---|---|
| A two-day question, just you | One notebook, a lockfile, a README line on how to run it |
| A model you'll maintain | uv project, `src/` package, tests, ruff, pre-commit, typed settings |
| A team on mixed laptops | The above plus a dev container |
| Heavy non-Python libraries (geospatial, CUDA, R) | conda with `conda-forge` and a lockfile |
| Data too big for memory | Laptop with DuckDB on a sample first, then a cloud job for the full run |
| Sensitive data | A managed notebook inside the company's cloud network, no local copies |
| Deep learning | A cloud GPU notebook to develop, jobs to train, checkpoints saved to storage |

## Mistakes I'd watch for

1. **Starting from the data.** "We have all these trips, what can we predict?" leads to
   models without a user. Start from the action.
2. **A target nobody could compute twice.** If two people would write different SQL for it,
   it isn't defined yet.
3. **Comparing with nothing, or with a straw man.** Beating the overall mean is easy.
   Compare with the best simple rule and with what happens today.
4. **Optimising the easy metric.** MAE preferred the 0.55 quantile here; the passenger
   preferred about 0.80. Ask what each mistake costs before you pick.
5. **Treating `requirements.txt` with bare names as a lockfile.** It installs something
   different next month. Here it differed the same day.
6. **Trusting the seed.** Row order alone moved one prediction by eight minutes while the
   MAE barely changed. Fix the order and the data as well, and compare runs on more than
   the headline score.
7. **Committing a secret and then "deleting" it.** Revoke it first. The history remembers.
8. **Building a platform before a baseline.** Two weeks of tooling around a project that a
   lookup table would have settled is the expensive way to learn that.

## Checklist

- The unit, prediction moment, target, horizon, action and cost of errors are written down.
- Two people would compute the same target from the definition.
- Every candidate column is marked known or not known at the prediction moment.
- One success metric, one model metric and the guardrails are agreed.
- At least three baselines are scored on held-out data, including today's process.
- Coverage, missing values, unexplained spread and a learning curve have been looked at.
- Permission to use the data for this purpose is confirmed.
- The brief has a "worth shipping if" and a "stop if", and its owner has agreed to both.
- The repository has a README, a `.gitignore` and a lockfile, and no data or secrets.
- Shared code is an installable package under `src/`.
- Settings are typed and checked at start-up, and `.env.example` lists the names.
- Seeds are explicit, row order is fixed, and input files have recorded hashes.
- On a clean clone, the README's commands reproduce the headline number.

## Go deeper

- [Google's Rules of Machine Learning](https://developers.google.com/machine-learning/guides/rules-of-ml):
  short, blunt advice, the first rules being about launching without ML and getting the
  metric right.
- [ML Atlas: ML System Design](https://yaksh-patel.github.io/ml-guide/#systemdesign): how
  the framing decisions carry through to a whole system.
- [ML Atlas: Evaluation Metrics](https://yaksh-patel.github.io/ml-guide/#metrics): the
  metrics to choose from, side by side.
- [Pro Git](https://git-scm.com/book/en/v2): the free book. The first three chapters are
  enough for daily work.
- [uv documentation](https://docs.astral.sh/uv/): projects, lockfiles and Python versions
  in one tool.
- [The src layout](https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/):
  the Python packaging guide on why the extra folder helps.
- [scikit-learn: common pitfalls](https://scikit-learn.org/stable/common_pitfalls.html): a
  good section on controlling randomness.
- [Reproducibility in PyTorch](https://docs.pytorch.org/docs/stable/notes/randomness.html):
  what can and can't be fixed when a GPU is involved.
