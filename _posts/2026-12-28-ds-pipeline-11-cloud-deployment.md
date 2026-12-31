---
title: "Part 11: Cloud and deployment, on AWS, Google Cloud and Azure"
date: 2026-12-28
categories: [ml-systems]
tags: [data-science-pipeline, deployment, cloud, mlops]
series: ds-pipeline
part: 11
series_child: true
read_time: 34
math: true
excerpt: "Batch or online, which cloud service is which, one worked deployment per cloud, and how to release a model so that a bad one can be undone."
---

[Part 10]({{ '/blog/2026/12/28/ds-pipeline-10-packaging/' | relative_url }}) ended with a
container image: a sealed box holding the trip-duration model, the code that builds its
features, and a small web service in front. This part puts that box somewhere other people
can use it. You come in with an image and a model version. You leave with a decision about
*how* predictions should be delivered, a batch job that is safe to run twice, a map between
the three big clouds, one deployment route on each, and a way to release a new model that
you can take back.

If you skipped earlier parts: the model predicts how many minutes a New
York taxi trip will take, at the moment of pickup. If you took Part 7 or 8,
[this section says what changes for you](#if-you-came-from-the-classification-or-unsupervised-track).

<aside class="in-short" aria-label="In short" markdown="1">

**In short**

- One trip takes 2.9 ms on one core. In batches it is 0.032 ms, so a month of trips takes about two minutes. [Size it before you rent it](#size-it-before-you-rent-it)
- A table of 384,216 answers worked out in advance covers 88% of May trips, with an MAE of 3.96 minutes against 3.91 for the live model. [Between batch and online](#the-option-between-batch-and-online)
- Running a new model in shadow needs about 491 trips to show it is better. A 50/50 split needs about 22,200. [Why shadow needs so few trips](#why-shadow-needs-so-few-trips)
- AWS, Google Cloud and Azure sell the same parts under different names. [One architecture](#one-architecture-three-sets-of-names)
- The three deployments were not run. The commands follow the docs. [Three deployments](#three-deployments-one-per-cloud)

</aside>

<details class="toc" markdown="1">
<summary>On this page</summary>

* toc
{:toc}

</details>

## Decide how predictions are delivered

"Deploy the model" can mean five different things. Pick one before you open a cloud
console, because it settles most of what follows.

- **Batch.** A scheduled job reads many rows, scores them all, writes a table and exits.
  Nobody waits for it.
- **Online** (also called real-time). A service stays running, takes a request, and answers
  in milliseconds while the caller waits.
- **Streaming.** A long-running job reads events from a queue as they arrive, scores each
  one, and writes the result to another queue or table. Nobody waits, but results are
  seconds old, not hours.
- **On-device**, or edge. The model ships inside a phone app, a browser or a machine. It
  works offline and the data never has to leave.
- **In the warehouse.** The model runs as a function inside SQL, next to the data. This is
  batch with less plumbing.

There is a sixth in between, **asynchronous**: the caller submits a request, gets a ticket,
and collects the answer later. It suits large inputs and slow models, such as transcribing
an hour of audio.

| | Timing | What you pay for, and when to start here |
|---|---|---|
| **Batch** | Inputs known hours ahead; answer needed by the next run | Minutes of computing per run. Start here when people read the result in a report, list or table |
| **Online** | Inputs known only at the request; answer needed in milliseconds | A service that is ready all day. For when a user or program is waiting |
| **Streaming** | Inputs arrive as events happen; answer needed in seconds | A job that never stops. For when events already flow through a queue |
| **On-device** | Inputs are on the device; answer needed instantly, offline | No servers for prediction. For privacy, no network, or huge volume |
| **In the warehouse** | Inputs already in a table; answer needed by the next query | Warehouse time. For when the model is simple and the users write SQL |

The question that decides it is: **when do you first know the inputs, and when is the answer
used?** If there are hours between the two, use batch. It has no uptime to guard, no
latency (waiting time) to tune, and a failed run can be repeated. I start from batch and ask
what would break.

Our model looks online by definition, since the pickup is only known at pickup. Hold that
thought: the numbers below show a cheaper option.

## Write a batch job that is safe to run twice

Scheduled jobs fail halfway and get retried. Someone re-runs last Tuesday because the input
was wrong. So a batch job has one property that matters more than speed: it must be
**idempotent**, meaning that running it twice leaves the same result as running it once.

Three habits get you there:

1. **One run owns one partition.** A partition is a folder (or table slice) for one day and
   one model version. The job may only write to its own.
2. **Replace, never append.** Appending is how a retry doubles your rows.
3. **Build the day somewhere else, then swap it in.** Readers never see half a day, and a
   run that fails leaves the old day as it was.

```python
import hashlib, json, os, shutil, uuid
from datetime import UTC, datetime
from pathlib import Path

import joblib
import pandas as pd
import pyarrow.parquet as pq

from taxi.data import AT_PICKUP, ROOT, TEST, load

MODEL = ROOT / "artifacts/duration_model.joblib"
OUT = ROOT / "artifacts/part11/predictions"


def model_version(path=MODEL) -> str:
    """The file's own fingerprint: same bytes, same version, on any machine."""
    return hashlib.sha256(path.read_bytes()).hexdigest()[:12]


def score_day(model, version: str, day: str, trips: pd.DataFrame,
              out: Path = OUT) -> Path:
    final = out / f"model_version={version}" / f"pickup_date={day}"
    # Build the day OUTSIDE the table, under a name no other run can have:
    # no reader's glob can see it, and two runs cannot trample each other.
    stage = out.with_name(out.name + "_staging") / uuid.uuid4().hex
    old = stage.with_name(stage.name + "_old")
    stage.mkdir(parents=True)
    try:
        pred = trips[["trip_id"]].copy()
        pred["predicted_min"] = model.predict(trips[AT_PICKUP]).round(3)
        if pred["predicted_min"].isna().any():
            raise ValueError(f"{day}: missing predictions")
        if pred["trip_id"].duplicated().any():
            raise ValueError(f"{day}: repeated trip ids")
        pred.to_parquet(stage / "part-0.parquet", index=False)
        # read back what was written
        on_disk = pq.read_metadata(stage / "part-0.parquet").num_rows
        if on_disk != len(trips):
            raise ValueError(f"{day}: {len(trips)} trips in, {on_disk} on disk")
        manifest = {"rows": on_disk, "model_version": version,
                    "scored_at": datetime.now(UTC).isoformat()}
        (stage / "_manifest.json").write_text(json.dumps(manifest))

        final.parent.mkdir(parents=True, exist_ok=True)
        if final.exists():
            os.replace(final, old)        # step the old day aside, whole
        try:
            os.replace(stage, final)      # publish: one rename
        except OSError:
            if old.exists() and not final.exists():
                os.replace(old, final)    # put the old day back
            raise
    finally:
        shutil.rmtree(stage, ignore_errors=True)
        shutil.rmtree(old, ignore_errors=True)
    return final
```

The order inside matters. Nothing touches the published day until the new one is complete
on disk and has been read back. Then two renames swap them, and only after that is the old
copy deleted. If anything fails on the way, the `finally` block clears the staging folder and
the day that was there before is still there.

A **backfill**, filling in many past days, is then only a loop:

```python
model, version = joblib.load(MODEL), model_version()
may = load(TEST)
may["trip_id"] = [f"2024-05-{i:06d}" for i in range(len(may))]

for day, trips in may.groupby(may["pickup_at"].dt.strftime("%Y-%m-%d")):
    score_day(model, version, day, trips)
```

I ran this on the 100,000 sampled trips of May 2024, the test month. It wrote 31 daily
partitions. I ran it again, and a checksum over every trip id and prediction was unchanged,
with still exactly 100,000 rows. The mean absolute error (MAE, the average size of the miss)
computed from those files is 4.30 minutes, which matches the figure from training. That last
comparison is the cheapest deployment test there is: score a known month through the real
job and check that you get the known number.

Some details that pay for themselves:

- **The model version is in the path.** Two versions can sit side by side, you can compare
  them, and going back means reading the other folder. If you built the bundle in Part 10,
  use the version in its metadata instead of a fingerprint.
- **The job checks rows in against rows on disk**, by reading the file back, and refuses
  to publish a partition with gaps, empty predictions or repeated ids.
- **The staging folder sits outside the table, with a random name.** A folder inside the
  table is picked up by any reader that scans `predictions/*/*/*.parquet`, and a fixed name
  lets two runs of the same day overwrite each other's half-written files.
- **Pass the day in as an argument.** A job that asks the clock what day it is cannot be
  re-run for last Tuesday.
- **Renaming a folder is a local-disk trick.** Even here there is an instant between the two
  renames when the day is missing, and a reader arriving just then finds no files. On cloud
  object storage it is worse, because moving many files is not one action. Use a table format with transactions (Iceberg or
  Delta, see [Part 3]({{ '/blog/2026/12/28/ds-pipeline-03-raw-data/' | relative_url }})) or
  your warehouse's "overwrite this partition" write.

## Size it before you rent it

Most sizing arguments end once someone measures two numbers: how fast is one core, and how
much work arrives. Here is the final model on one core, called with bigger and bigger
batches.

<figure class="sketch sketch--wide">
  {% include run-label.html run="yes" text="the final model on one core of a laptop" %}
  <div class="sketch-frame">{% include diagram-ds11-batch-size.html %}</div>
  <figcaption>Measured on one core of a laptop. Grouping trips cuts the computing time for each one about ninety-fold, and makes the caller wait longer.</figcaption>
</figure>

{% include run-label.html run="yes" text="the final model on one core of a laptop" %}

| Trips per call | Time for the call | Time per trip | Trips per second |
|---:|---:|---:|---:|
| 1 | 2.9 ms | 2.9 ms | 351 |
| 100 | 6.0 ms | 0.060 ms | 16,600 |
| 1,000 | 32 ms | 0.032 ms | 30,800 |
| 100,000 | 3.2 s | 0.032 ms | 31,600 |

Almost all of the 2.9 ms for a single trip is fixed overhead: building a small table, the
joins, the column checks. That overhead is paid once per call, so batches share it.

Now the work arriving. The full TLC file for May 2024 has 3,723,800 trips in the month (I
work with a sample of it, but demand has to be counted on all of it). That averages 1.4
pickups a second, and the busiest single minute of the month had 3.9 a second.

**Batch.** 3.7 million trips at 31,600 a second is about two minutes on one core, for the
whole month. No cluster, no Spark.

**Online.** The number of cores kept busy is arrivals per second times seconds of work per
request. Divide by how full you are willing to run each core:

$$
\text{copies} = \left\lceil \frac{\lambda \, s}{u} \right\rceil
$$

where $$\lambda$$ is requests per second at the peak, $$s$$ is seconds of one core's time per
request, and $$u$$ is target utilisation, say 0.6. Here
$$3.9 \times 0.0029 / 0.6 \approx 0.02$$, so one single-core copy has about fifty times the
capacity it needs. At a hundred times the traffic the answer would be two. You would still
run two today if an outage matters, so that one can die without anyone noticing, but that is
a decision about failure and not about load.

Keep $$u$$ well below 1. Requests arrive in clumps, and as a core approaches full, the queue
in front of it grows without limit. Time the slow calls too, not only the typical one: over
500 single calls I saw a median of 3.1 ms and a 99th percentile of 5.3 ms. An earlier
run, with the laptop busier with other work, gave a median of 3.0 ms and a 99th
percentile of 37 ms. Sharing a machine shows up in the tail long before it shows in the
median. These timings also leave out the network and the web
framework; Part 10 measures the service itself, and
[sets the three figures for one trip side by side]({{ '/blog/2026/12/28/ds-pipeline-10-packaging/#three-figures-for-one-trip' | relative_url }}).

### The option between batch and online

If the inputs come from a small enough set, you can score **every likely request in
advance** and serve a lookup. I took the 2,287 routes that make up 90% of the training
trips, crossed them with 24 hours and 7 weekdays, fixed the passenger count and vendor at
their usual values and the month at the one being served, and scored the lot: 384,216 rows,
8 seconds, a 2.1 MB file.

On the test month that table covers 88% of trips. On those trips its MAE is 3.96 minutes,
against 3.91 for the live model. So one scheduled job and a key-value lookup get within 0.05
minutes of the online service for most requests, with a fallback (the service, or the pickup
zone's median) for the rest. The rest are the hard ones, though: on the 12% of trips the
table misses, the live model's own MAE is 7.2 minutes. A lookup takes the easy traffic off
the service; it doesn't make the rare routes any easier.

That is the sort of thing to check before you commit to running a service. It stops working
once a live input matters, such as current traffic or a user's last click, or once there
are too many combinations. I'll deploy the online service below anyway, because you will
need to know how.

## One architecture, three sets of names

The three big clouds sell much the same parts. Learn the drawing once and the names become
vocabulary. Google's machine-learning service has a new name, the Gemini Enterprise Agent
Platform (formerly Vertex AI); from here on I call it Agent Platform.

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds11-architecture.html %}</div>
  <figcaption>The same machine-learning system on AWS, Google Cloud and Azure. Black arrows carry data and models forward; the green one brings the truth back.</figcaption>
</figure>

Three things in the picture are easy to miss. One **pinned model version** feeds both the
batch job and the service, so they can't disagree. The predictions and the real outcomes
both go to monitoring, because without the outcome you can never say whether the model still
works ([Part 13]({{ '/blog/2026/12/28/ds-pipeline-13-monitoring/' | relative_url }})). And
identity, secrets and networking wrap around everything; they are not a box you add later.

### Names that changed recently

I checked these in the official docs in December 2026. Older tutorials will use the old
names.

- **Vertex AI became Agent Platform in April 2026.** The
  [release notes](https://docs.cloud.google.com/gemini-enterprise-agent-platform/release-notes)
  list every rename: Vertex AI Pipelines is now Agent Platform Pipelines, Vertex AI Feature
  Store is Agent Platform Feature Store, and so on. Google's own pages are not yet
  consistent. The registry's page calls it Model Registry on Gemini Enterprise Agent
  Platform, the monitoring page says plain Model Monitoring, and some page titles say just
  "Gemini platform". The commands are still `gcloud ai ...`.
- **SageMaker is now two things.** The service for building and hosting models has been
  [Amazon SageMaker AI](https://docs.aws.amazon.com/sagemaker/latest/dg/whatis.html) since
  December 2024. Plain "Amazon SageMaker" is a wider data and analytics platform.
- **AWS App Runner is
  [closed to new customers](https://docs.aws.amazon.com/apprunner/latest/dg/apprunner-availability-change.html).**
  AWS points to ECS Express Mode instead, which is what I use below.
- **Several SageMaker AI features
  [stopped taking new customers](https://aws.amazon.com/about-aws/whats-new/2026/06/aws-service-availability/)
  on 30 July 2026**, including Model Monitor, Clarify, Debugger and Ground Truth. Existing
  users keep them. In place of Model Monitor, AWS
  [points new customers](https://docs.aws.amazon.com/sagemaker/latest/dg/model-monitor-availability-change.html)
  to open-source monitoring solutions that run in your own account, built on MLflow and
  Evidently, with CloudWatch for the service metrics.
- **Azure Machine Learning keeps its name.** Its old Python SDK v1
  [lost support on 30 June 2026](https://learn.microsoft.com/en-us/previous-versions/azure/machine-learning/introduction?view=azureml-api-1);
  use v2 (`azure-ai-ml`).

### Building the model

{% include run-label.html run="no" %}

| Job | Service on each cloud |
|---|---|
| Files | **AWS:** S3<br>**Google:** Cloud Storage<br>**Azure:** Blob Storage, Data Lake Storage |
| Warehouse | **AWS:** Redshift<br>**Google:** BigQuery<br>**Azure:** Fabric Data Warehouse |
| Notebooks | **AWS:** SageMaker Studio (JupyterLab)<br>**Google:** Agent Platform Workbench, Colab Enterprise<br>**Azure:** Azure ML compute instances |
| Managed training | **AWS:** SageMaker AI training jobs<br>**Google:** Agent Platform Managed Training<br>**Azure:** Azure ML jobs |
| ML pipelines | **AWS:** SageMaker Pipelines<br>**Google:** Agent Platform Pipelines<br>**Azure:** Azure ML pipelines |
| Experiment tracking | **AWS:** managed MLflow on SageMaker AI<br>**Google:** Experiments on Agent Platform<br>**Azure:** Azure ML, through MLflow |
| Model registry | **AWS:** SageMaker Model Registry<br>**Google:** Model Registry on Agent Platform<br>**Azure:** Azure ML model registry and shared registries |
| Feature store | **AWS:** SageMaker Feature Store<br>**Google:** Agent Platform Feature Store<br>**Azure:** Azure ML managed feature store |
| Image registry | **AWS:** ECR<br>**Google:** Artifact Registry<br>**Azure:** Container Registry (ACR) |

### Running and guarding it

{% include run-label.html run="no" %}

| Job | Service on each cloud |
|---|---|
| Virtual machines | **AWS:** EC2<br>**Google:** Compute Engine<br>**Azure:** Virtual Machines |
| Run a container, no servers | **AWS:** ECS on Fargate, ECS Express Mode<br>**Google:** Cloud Run<br>**Azure:** Container Apps |
| Short functions | **AWS:** Lambda<br>**Google:** Cloud Run functions<br>**Azure:** Functions |
| Managed Kubernetes | **AWS:** EKS<br>**Google:** GKE<br>**Azure:** AKS |
| Managed model endpoint | **AWS:** SageMaker AI real-time, serverless, async<br>**Google:** Agent Platform Endpoints<br>**Azure:** Azure ML online endpoints |
| Batch scoring | **AWS:** Batch Transform, AWS Batch<br>**Google:** Agent Platform Batch Inference, Cloud Run jobs, Batch<br>**Azure:** Azure ML batch endpoints, Container Apps jobs |
| Event stream | **AWS:** Kinesis Data Streams<br>**Google:** Pub/Sub<br>**Azure:** Event Hubs |
| Stream processing | **AWS:** Managed Service for Apache Flink<br>**Google:** Dataflow<br>**Azure:** Stream Analytics |
| Schedule | **AWS:** EventBridge Scheduler<br>**Google:** Cloud Scheduler<br>**Azure:** scheduled Container Apps jobs, Azure ML schedules |
| Logs and metrics | **AWS:** CloudWatch<br>**Google:** Cloud Logging, Cloud Monitoring<br>**Azure:** Azure Monitor |
| Model monitoring | **AWS:** open-source monitoring solutions on SageMaker AI, with CloudWatch<br>**Google:** Model Monitoring (part of Agent Platform)<br>**Azure:** Azure ML model monitoring |
| Identity for a program | **AWS:** IAM role<br>**Google:** service account<br>**Azure:** managed identity (Entra ID) |
| Secrets | **AWS:** Secrets Manager<br>**Google:** Secret Manager<br>**Azure:** Key Vault |
| Private access | **AWS:** PrivateLink<br>**Google:** Private Service Connect, VPC Service Controls<br>**Azure:** Private Link |
| Interruptible machines | **AWS:** EC2 Spot, Fargate Spot<br>**Google:** Spot VMs<br>**Azure:** Spot VMs |
| Cost tools | **AWS:** Cost Explorer, Budgets<br>**Google:** Cloud Billing reports, budgets<br>**Azure:** Microsoft Cost Management |

The rows are parallels, not equals. Cloud Run and Container Apps can drop to zero copies
when idle, while an ECS Express service keeps at least one running by default. Google and
Azure have a model monitoring product you can sign up for today, while AWS points new
customers to open-source solutions they run themselves.

### Databricks and Snowflake

Both run on top of all three clouds, and many teams meet them first.

{% include run-label.html run="no" %}

| Job | Databricks | Snowflake |
|---|---|---|
| Registry | [Models in Unity Catalog](https://docs.databricks.com/aws/en/machine-learning/manage-model-lifecycle/) (MLflow) | [Snowflake Model Registry](https://docs.snowflake.com/en/developer-guide/snowflake-ml/model-registry/overview) |
| Online | [Model Serving](https://docs.databricks.com/aws/en/machine-learning/model-serving/) | a REST endpoint from the registry, on [Snowpark Container Services](https://docs.snowflake.com/en/developer-guide/snowpark-container-services/overview) |
| Batch | a scheduled job over a table | call the model from SQL or Python |
| Features | [Databricks Feature Store](https://docs.databricks.com/aws/en/machine-learning/feature-store/) | [Snowflake Feature Store](https://docs.snowflake.com/en/developer-guide/snowflake-ml/feature-store/overview) |
| Monitoring | [data profiling](https://docs.databricks.com/aws/en/data-governance/unity-catalog/data-quality-monitoring/data-profiling) on inference tables | [ML Observability](https://docs.snowflake.com/en/developer-guide/snowflake-ml/model-registry/model-observability) |

If your data already lives in one of them, scoring there usually beats moving the data out.
The clouds' own warehouses can do it as well:
[BigQuery ML](https://docs.cloud.google.com/bigquery/docs/bqml-introduction) imports ONNX
and XGBoost models,
[Redshift ML](https://docs.aws.amazon.com/redshift/latest/dg/machine_learning.html) builds
prediction functions through SageMaker AI, and Fabric has a
[PREDICT function](https://learn.microsoft.com/en-us/fabric/data-science/model-scoring-predict)
for models saved with MLflow, LightGBM included. The catch is that your feature code has to
go in too. Ours is a Python class, so in most of these it would need rewriting in SQL, and
then there are two versions to keep equal.

## Container service or managed endpoint?

Each cloud gives you two sensible homes for an online model.

A **container service** (ECS, Cloud Run, Container Apps) runs any web app. It knows nothing
about models. A **managed model endpoint** (SageMaker AI, Agent Platform, Azure ML) knows
about model versions, GPUs and splitting traffic between models.

| | Container service | Managed endpoint |
|---|---|---|
| Your container must | listen on a port | follow the platform's contract |
| Idle cost | zero on some | usually at least one machine, unless you set up a scale-to-zero option |
| GPUs | some | a wider choice |
| Traffic splitting | by app revision | by model variant, sometimes with shadow traffic built in |
| Moves to another cloud | easily | with rework |
| Choose it when | the model is small and the team runs web services | models are large, many, or need GPUs and audit trails |

For an 8 MB LightGBM model I'd take the container service every time.

The "contract" is less frightening than it sounds.
[SageMaker AI](https://docs.aws.amazon.com/sagemaker/latest/dg/your-algorithms-inference-code.html)
calls `GET /ping` and `POST /invocations` on port 8080.
[Google](https://docs.cloud.google.com/gemini-enterprise-agent-platform/machine-learning/predictions/custom-container-requirements)
lets you name the paths, but its standard prediction route insists on the shape:
`{"instances": [...]}` in, `{"predictions": [...]}` out.
[Azure ML](https://learn.microsoft.com/en-us/azure/machine-learning/how-to-deploy-custom-container?view=azureml-api-2)
lets you name the liveness, readiness and scoring routes. So a thin layer over the Part 10
service covers all three:

{% include run-label.html run="part" text="with FastAPI's test client, not on a real endpoint" %}

```python
from typing import Annotated

from pydantic import BaseModel, Field

from service.app import Batch, Trip, app, predict_batch, ready


class Instances(BaseModel):
    instances: Annotated[list[Trip], Field(min_length=1, max_length=1000)]


app.add_api_route("/ping", ready, methods=["GET"])
app.add_api_route("/invocations", predict_batch, methods=["POST"])


@app.post("/predict/instances")
def predict_instances(body: Instances) -> dict:
    return {"predictions": predict_batch(Batch(trips=body.instances)).predictions}
```

I ran those routes in-process with FastAPI's test client (from the repo root, with
`python -m parts.part11_managed`, so that `service` can be imported), and they return the
same 9.6 minutes for a test trip as `/predict` does. I have not put them on a real endpoint.

Note that
`/ping` points at the readiness check and not at a fixed "ok". AWS recommends exactly that: a
`/ping` that always says yes keeps sending traffic to a copy whose model failed to load. One
more catch: SageMaker AI starts your container with the argument `serve`, which replaces the
image's default command, so the image needs a program of that name. The same page says
SageMaker AI expects the container to run as root, while Part 10's image deliberately runs
as an ordinary user. A managed endpoint is a second image, built for that platform.

## Three deployments, one per cloud

I haven't run these here. The commands follow the official docs linked in each section,
checked in December 2026. They assume the `Dockerfile` from Part 10, whose service listens on
port 8080, and that you have signed in with the cloud's command-line tool. All three have
the same four steps: make a place for images, push, run with an identity of its own, call it.

Build once, for the processor type the service will run on. All three examples below use
ordinary x86 machines, so on an Apple Silicon laptop, forgetting `--platform` gives you an
image that won't start there.

{% include run-label.html run="no" %}

```bash
docker build --platform linux/amd64 -t taxi-duration:1.0.0 .
```

### Google Cloud: Cloud Run

{% include run-label.html run="no" %}

```bash
PROJECT=my-project; REGION=us-central1
IMAGE=$REGION-docker.pkg.dev/$PROJECT/ml/taxi-duration:1.0.0

gcloud artifacts repositories create ml \
  --repository-format=docker --location=$REGION
gcloud auth configure-docker $REGION-docker.pkg.dev
docker tag taxi-duration:1.0.0 $IMAGE && docker push $IMAGE

# an identity of its own, with no permissions yet
gcloud iam service-accounts create taxi-duration
gcloud run deploy taxi-duration --image $IMAGE --region $REGION --port 8080 \
  --service-account taxi-duration@$PROJECT.iam.gserviceaccount.com \
  --cpu 1 --memory 1Gi --min-instances 0 --max-instances 3 \
  --no-allow-unauthenticated

URL=$(gcloud run services describe taxi-duration --region $REGION \
  --format 'value(status.url)')
curl -X POST $URL/predict \
  -H "Authorization: Bearer $(gcloud auth print-identity-token)" \
  -H 'Content-Type: application/json' \
  -d '{"pickup_zone": 161, "dropoff_zone": 237, "pickup_at": "2024-05-14T18:00:00"}'
```

`--no-allow-unauthenticated` means only callers holding the
[Cloud Run Invoker role](https://docs.cloud.google.com/run/docs/securing/managing-access)
get through. Docs:
[pushing images](https://docs.cloud.google.com/artifact-registry/docs/docker/pushing-and-pulling),
[deploying](https://docs.cloud.google.com/run/docs/deploying).

### AWS: ECS Express Mode

Express Mode takes an image and two IAM roles, then creates a service on Fargate (containers
without machines to manage), a load balancer with HTTPS, scaling and logs. Create the two
roles once, as the
[tutorial](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/express-service-getting-started.html)
shows: one lets ECS pull the image and write logs, the other lets it build the load balancer.

{% include run-label.html run="no" %}

```bash
ACCOUNT=123456789012; REGION=us-east-1
REGISTRY=$ACCOUNT.dkr.ecr.$REGION.amazonaws.com

aws ecr create-repository --repository-name taxi-duration --region $REGION
aws ecr get-login-password --region $REGION | \
  docker login --username AWS --password-stdin $REGISTRY
docker tag taxi-duration:1.0.0 $REGISTRY/taxi-duration:1.0.0
docker push $REGISTRY/taxi-duration:1.0.0

aws ecs create-express-gateway-service --region $REGION \
  --service-name taxi-duration \
  --execution-role-arn arn:aws:iam::$ACCOUNT:role/ecsTaskExecutionRole \
  --infrastructure-role-arn arn:aws:iam::$ACCOUNT:role/ecsInfrastructureRoleForExpressServices \
  --primary-container "{\"image\":\"$REGISTRY/taxi-duration:1.0.0\",\"containerPort\":8080}" \
  --cpu 1 --memory 2 --health-check-path /ready \
  --scaling-target '{"minTaskCount":1,"maxTaskCount":3}' \
  --monitor-resources
```

The command prints the service's HTTPS address, which ends in `.ecs.us-east-1.on.aws`. I
passed no task role, so the code inside the container holds no AWS permissions at all.

**This service is public by default.** Express Mode puts an internet-facing load balancer in
your default network, and our app doesn't check who is calling. For an internal model, pass
private subnets with `--network-configuration`, which
[makes the load balancer internal](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/express-service-work.html),
or put authentication in the app.

### Azure: Container Apps

{% include run-label.html run="no" %}

```bash
RG=taxi; LOCATION=eastus
ACR=mytaxiregistry        # must be unique across Azure

az group create --name $RG --location $LOCATION
az acr create --resource-group $RG --name $ACR --sku Basic
SERVER=$(az acr show --name $ACR --query loginServer --output tsv)
az acr login --name $ACR
docker tag taxi-duration:1.0.0 $SERVER/taxi-duration:1.0.0
docker push $SERVER/taxi-duration:1.0.0

az identity create --name taxi-duration --resource-group $RG
ID=$(az identity show --name taxi-duration --resource-group $RG \
  --query id --output tsv)

az containerapp env create --name taxi-env --resource-group $RG \
  --location $LOCATION
az containerapp create --name taxi-duration --resource-group $RG \
  --environment taxi-env \
  --image $SERVER/taxi-duration:1.0.0 --registry-server $SERVER \
  --user-assigned $ID --registry-identity $ID \
  --target-port 8080 --ingress internal \
  --cpu 0.5 --memory 1Gi --min-replicas 0 --max-replicas 3 \
  --revisions-mode multiple --revision-suffix v100
```

The identity is what pulls the image, so no registry password exists to leak.
`--ingress internal` keeps the app off the internet, so you call it from another app in the
same environment; `external` opens it, and then you should
switch on
[authentication](https://learn.microsoft.com/en-us/azure/container-apps/authentication).
Docs: [first app](https://learn.microsoft.com/en-us/azure/container-apps/tutorial-deploy-first-app-cli),
[pulling with an identity](https://learn.microsoft.com/en-us/azure/container-apps/managed-identity-image-pull).

### Clean up

Delete what you made as soon as you finish trying it. In Azure, `az group delete --name taxi`
removes everything in the group. In Google Cloud, delete the service and the image
repository, or the whole project. In AWS, `aws ecs delete-express-gateway-service` takes the
service away; check that the load balancer went too, since a load balancer bills while idle.

Typing commands is right for learning and wrong for a team.
[Part 12]({{ '/blog/2026/12/28/ds-pipeline-12-cicd/' | relative_url }}) moves them into a
pipeline and into infrastructure as code.

## Autoscaling and cold starts

**Autoscaling** adds copies when load rises and removes them when it falls. The platform
watches a signal and tries to hold it near a target. The signals differ: ECS Express uses
[CPU at 60%](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/express-service-work.html)
unless you change it, Cloud Run uses
[CPU and concurrent requests](https://docs.cloud.google.com/run/docs/about-instance-autoscaling),
and Container Apps uses
[concurrent requests, or rules you write](https://learn.microsoft.com/en-us/azure/container-apps/scale-app)
on things like CPU or queue length.

- **Pick the signal that actually runs out.** For our CPU-bound model, CPU is right. For a
  model waiting on a GPU, CPU looks idle while requests pile up; use concurrency or queue
  length.
- **Set a maximum.** Without a sensible one, a loop in someone's client becomes your bill.
- **Scale up fast, down slowly.** Otherwise the number of copies bounces up and down.

A **cold start** is the delay when a request arrives and no copy is running. The platform
must fetch the image, start the process and load the model first. Many of the causes are in
your hands: image size, slow imports, large model files. If the delay is not acceptable, keep
one copy warm (`--min-instances 1`, `--min-replicas 1`) and pay for it. Scaling to zero is
right for test environments and for services used now and then.

Two settings go with this. A **readiness** check says "send me traffic", and should only pass
once the model is loaded. A **liveness** check says "I'm not stuck", and should not depend on
a database or another service, or a slow dependency will make the platform restart healthy
copies.

### GPUs

Tree models and linear models rarely need one to make predictions. For neural networks, start
with a CPU and measure, because small models are often fast enough. When you do need a GPU,
the art is in keeping it busy: group requests into small batches on the server, share one GPU
between models, or use the async or batch route.
[Cloud Run](https://docs.cloud.google.com/run/docs/configuring/services/gpu) and
[Container Apps](https://learn.microsoft.com/en-us/azure/container-apps/gpu-serverless-overview)
both offer GPUs that scale to zero. Check your quota (the cloud's limit on what you may start)
early; you may have to ask for GPUs.

## Kubernetes in plain words

Kubernetes is a system that runs containers across a group of machines. You write down what
you want ("three copies of this image, this much memory, this port") and it keeps making
reality match. If a machine dies, it starts the copies elsewhere.

Five words cover most conversations:

- **Pod**: one running copy of your app (usually one container).
- **Deployment**: how many pods of which image, and how to replace them.
- **Service**: one stable address in front of the pods.
- **Ingress** or **Gateway**: the door from outside.
- **Horizontal Pod Autoscaler**: changes the number of pods as load changes.

Every cloud sells it managed (EKS, GKE, AKS) and each has a mode that looks after the
machines for you too: [EKS Auto Mode](https://docs.aws.amazon.com/eks/latest/userguide/automode.html),
[GKE Autopilot](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/autopilot-overview)
and [AKS Automatic](https://learn.microsoft.com/en-us/azure/aks/intro-aks-automatic).

Use it if your company already runs it and has people who look after it. Then your model is
one more deployment. Don't adopt it for one model: Cloud Run or Container Apps give you
scaling, health checks and gradual releases without the upgrades and the vocabulary.

## Release a new model without betting on it

Offline scores say the new model is better. They can't say whether it is slow under load,
whether a feature arrives empty in production, or whether people react badly to it. Release
strategies are ways to find out while few people are exposed.

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds11-release.html %}</div>
  <figcaption>Four ways to move traffic from the current model (grey) to the new one (green).</figcaption>
</figure>

- **Shadow.** The new model gets a copy of every request. Its answers are logged and never
  used, so users are not exposed to them. It costs a second service.
- **Canary.** A small share of real traffic goes to the new model, and the share grows if
  nothing breaks.
- **Blue-green.** Two full environments; switch all traffic at once; keep the old one warm.
- **Rolling.** Replace copies a few at a time. Common as a default, and fine for code
  changes. For a while both versions answer, and undoing it takes as long as doing it.
- **A/B test.** A fixed random split, held for a planned sample size, to measure an effect
  on people. It is an experiment, with everything that implies
  ([ML Atlas: A/B testing](https://yaksh-patel.github.io/ml-guide/#abtest)).

A canary and an A/B test look alike and answer different questions. The canary asks "is
anything broken?" and watches errors and latency for minutes or hours. The A/B test asks "is
it better?" and watches a business measure for days or weeks. Split an A/B test by user, not
by request, or the same person gets both models.

**Champion and challenger** is a habit more than a method: there is always a current best (the
champion), and any candidate has to beat it on the same data before it takes over. Shadow
mode is the natural place to hold that contest.

### Why shadow needs so few trips

Shadow has a statistical advantage that is easy to overlook. Both models score the *same*
trips, so you can subtract their errors trip by trip, and much of the ordinary difference
between an easy trip and a hard one cancels out. In a split, each model gets different trips
and that noise stays in.

I measured it with two real candidates, both trained on January to March and compared on
May: LightGBM with default settings (MAE 4.631) and with tuned settings (4.395), a gain of
0.236 minutes. To detect that gain with 80% power at the 5% level, you need roughly:

{% include run-label.html run="yes" text="trip counts calculated from errors measured on May 2024" %}

| Design | Trips needed | At the average pickup rate |
|---|---:|---:|
| Shadow, same trips to both | 491 | 6 minutes |
| 50/50 split | 22,200 | 4.4 hours |
| 5% canary | 108,000 | 22 hours |

The first row is $$n = (z\,\sigma_d / \delta)^2$$, where $$\delta$$ is the gain,
$$\sigma_d$$ is the spread of the trip-by-trip difference in absolute error (1.87 minutes
here) and $$z = 1.96 + 0.84$$ for those error rates. The other rows use the spread of each
model's own errors instead, about 6 to 6.5 minutes, divided between the two groups. The
last column is how long that many pickups take to arrive; add the length of the trips
themselves, because an error can only be measured once the trip has ended.

The formulas treat trips as independent, and they aren't quite: six minutes of one rainy
evening is not New York. I would still run a shadow for a full week to see every hour and
day. The ratio is the lesson, about 45 to 1 between the first two rows. It also says a small
canary is a poor judge of accuracy; use it to catch breakage.

Shadow has one blind spot. If the prediction changes what happens next (a discount, a
ranking, a route), the shadow model's choices never take effect, so you can't see their
consequences. Then you need the A/B test.

### Doing it on each cloud

On Cloud Run, deploy the new version with no traffic and a tag, test it on its own address,
then move traffic
([docs](https://docs.cloud.google.com/run/docs/rollouts-rollbacks-traffic-migration)). As
before, I haven't run these:

{% include run-label.html run="no" %}

```bash
gcloud run deploy taxi-duration --image $NEW_IMAGE --region $REGION \
  --no-traffic --tag candidate
gcloud run services update-traffic taxi-duration --region $REGION \
  --to-tags candidate=5
# undo
gcloud run services update-traffic taxi-duration --region $REGION \
  --to-revisions $OLD_REVISION=100
```

On Container Apps, pin traffic to the current revision *first*, so that a new one starts with
none ([docs](https://learn.microsoft.com/en-us/azure/container-apps/blue-green-deployment)):

{% include run-label.html run="no" %}

```bash
az containerapp ingress traffic set --name taxi-duration --resource-group $RG \
  --revision-weight taxi-duration--v100=100
az containerapp update --name taxi-duration --resource-group $RG \
  --image $SERVER/taxi-duration:1.1.0 --revision-suffix v110
az containerapp ingress traffic set --name taxi-duration --resource-group $RG \
  --revision-weight taxi-duration--v100=95 taxi-duration--v110=5
```

ECS Express Mode does a canary by itself on every update: 5% of traffic, a three-minute wait,
then all of it, with an
[automatic rollback](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/express-service-update-full.html)
if too many requests return errors. Notice what that can't see. A model that answers "7
minutes" to everything returns status 200 every time.

The managed endpoints go further. SageMaker AI has
[shadow tests](https://docs.aws.amazon.com/sagemaker/latest/dg/shadow-tests.html) and
[deployment guardrails](https://docs.aws.amazon.com/sagemaker/latest/dg/deployment-guardrails.html),
and Azure ML can
[mirror traffic](https://learn.microsoft.com/en-us/azure/machine-learning/how-to-safely-rollout-online-endpoints?view=azureml-api-2)
to a new deployment.

### Rollback is a feature you build

Going back should be one command that anyone on call can run, and you should have run it
once on a quiet day. That needs the previous image kept and addressed by an exact version
(never `latest`), the model version returned with every response, and requests and responses
that stay compatible between neighbouring versions. The awkward case is a new model that
needs a new input: add the field as optional first, ship that, and only then ship the model
that uses it.

## Identity, networks and secrets

Many cloud accidents are permission accidents. Five rules cover the common ones.

**Give each workload its own identity.** An IAM role, a service account or a managed identity
belongs to the program, and the cloud hands it short-lived credentials automatically. The
batch job and the service should have different ones.

**Grant the least that works.** Our service reads nothing from the cloud at run time, because
the model is inside the image, so its code needs no cloud permissions at all. The batch job
needs to read one path and write another. If a tutorial tells you to attach an administrator
role, stop. An attacker who gets into your container can do whatever its identity can do.

**No keys in code, images or committed files.** Long-lived keys leak. Where a real secret
is unavoidable, such as a third-party API key, keep it in the secret manager and let the
platform inject it by reference
([Cloud Run](https://docs.cloud.google.com/run/docs/configuring/services/secrets),
[Container Apps](https://learn.microsoft.com/en-us/azure/container-apps/manage-secrets)).

**Keep it off the internet unless users are on the internet.** Private networking means the
service has no public address, and traffic to storage or the registry stays on the
provider's network. Check the default: as we saw, one of the three routes above is public
unless you say otherwise.

**Encrypt, and know who holds the key.** The main storage services encrypt data at rest by
default. Use HTTPS for everything in motion. Keys you manage yourself are for when a regulator
or customer requires it.

And treat predictions and logged requests as data about people when they are. They need the
same access rules and deletion dates as the table they came from.

## What it costs, and why

I won't quote prices: they differ by region and change. The pricing pages are linked at the
end. What doesn't change is what drives the bill.

- **Idle time is often the big one.** Scoring every May trip one at a time takes 3.7 million
  times 2.9 ms, about 3 hours of one core. May has 744 hours. A machine kept on all month to
  do that is idle more than 99% of the time. Batch, scale-to-zero, or sharing a machine with
  other services all attack the same waste.
- **Forgotten things**: test endpoints, notebooks left on over a weekend, load balancers,
  old disks and images. Tag every resource with an owner and list them monthly.
- **Moving data** out of a cloud or between regions. Keep computing in the same region as
  the data.
- **Logs.** Storing every full request forever can cost more than a small model does. Set a
  retention period.

Then the levers, in the order I'd pull them: turn off what nobody uses; choose batch over
online where you can; pick a smaller machine using measured CPU and memory; run training and
batch jobs on interruptible (spot) machines, which are cheaper because the cloud may take
them back, and which an idempotent job survives; and only then commit to one or three years
for a discount.

Set a budget alert on the first day, before the first deployment. Remember that an alert tells
you about spending. On its own it does not stop it.

## Agree what "working" means

A **service level objective** (SLO) is a target for reliability, written down. You choose an
indicator you can measure, a target, and a window: "99.9% of requests in the last 30 days
answered correctly in under 200 ms". The gap to 100% is the **error budget**: 99.9% over 30
days allows about 43 minutes of complete failure. While budget is left, ship. When it is gone,
stop shipping features and fix reliability.

For models I'd write three:

| Indicator | Example target |
|---|---|
| Availability and speed, for the service | 99.9% of requests succeed in under 200 ms, over 30 days |
| Freshness, for batch | today's partition is complete by 06:00 on 99% of days |
| Quality, once outcomes arrive | weekly MAE stays under an agreed limit |

These are examples; ask what the user of the prediction would notice. Each extra nine costs a
great deal more than the last one, and a dispatcher who falls back to the route's usual time
for a minute may not care. That fallback is worth designing: decide what the caller does when
the model doesn't answer.

## Choosing a cloud, and whether to use several

For most people the choice is already made: **use the one that holds your data and your
colleagues' skills.** If you do have a free choice:

- **Google Cloud** if BigQuery appeals as the centre of things. Cloud Run is the shortest way
  I know from image to address.
- **AWS** if you want a very wide set of parts, and accept that you will assemble more of
  them yourself.
- **Azure** if the company runs on Microsoft, since identity, contracts and Fabric or Power BI
  are probably already there.

Those are opinions, not measurements. For a small model like ours any of them will do.

**Multi-cloud** usually means two of everything: two permission systems, two bills, two sets
of failures, and paying to move data between them. There are good reasons, such as a
regulator, an acquisition or a customer's demand. "Avoiding lock-in" on its own is rarely
enough. You get most of that benefit cheaply by keeping the things that matter portable: a
container image, a model in an open format, tables in Parquet or Iceberg, and infrastructure
written as code. The same image is used in all three routes above. The managed endpoint, the
pipeline definition and the permissions would not move so easily.

## Which one when

| Your situation | Start with |
|---|---|
| Scores feed a report, a list or a campaign | a scheduled batch job writing a partitioned table |
| The possible inputs are few | score them all in advance, serve a lookup |
| Data lives in a warehouse and features are SQL | score in the warehouse |
| Small model, live requests, uneven traffic | Cloud Run or Container Apps, scaling to zero |
| Small model, live requests, on AWS | ECS Express Mode |
| Large neural network, GPU | a managed endpoint |
| Big files or slow models | an async endpoint, or a queue in front of a job |
| Reaction needed within seconds, no one waiting | a stream processor |
| No network, or private data | on the device ([LiteRT](https://developers.google.com/edge/litert), [ONNX Runtime](https://onnxruntime.ai/docs/tutorials/mobile/)) |
| Many teams, a platform group already exists | their Kubernetes |

## If you came from the classification or unsupervised track

**If you came by the classification track**, everything above holds, with one addition: deploy
the threshold as versioned configuration next to the model. Return the probability together
with the decision, so that the threshold can move without a new model.

**If you came by the unsupervised track**, batch is nearly always right. Clusters usually
describe things that change slowly, such as zones or customers, so assign them once a day or
a week and write a table: `id, cluster, distance_to_centre, model_version, assigned_on`.
Three cautions:

- Assign new points with the *saved* scaler and centres. Never refit inside the scoring job,
  because cluster 2 today may be cluster 5 tomorrow.
- Some methods have no natural way to place a new point, DBSCAN and t-SNE among them. Check
  [Part 8]({{ '/blog/2026/12/28/ds-pipeline-08-unsupervised/' | relative_url }}) before you
  promise one.
- When you do refit, match new clusters to old ones and tell the people who gave them names.

An anomaly score is different. It often has to run online or on a stream, since an alert a
day late may be of little use.

## Mistakes I'd watch for

1. **Building a service nobody needed.** The result was read once a morning.
2. **A batch job that appends.** The first retry doubles the numbers, and nobody spots it for
   a week.
3. **Tagging images `latest`.** You can't say what is running, and you can't go back to it.
4. **Two copies of the feature code**, one in the batch job and one in the service. They will
   drift. Ship one package.
5. **Judging a model by a small canary.** Five per cent of traffic shows breakage. Our example
   needed 108,000 trips to show a quarter of a minute.
6. **A health check that always says yes.** The platform sends requests to a copy with no
   model.
7. **An open endpoint.** A default setting put it on the internet, with an administrator role
   attached.
8. **Copying an old tutorial.** Many names in this field changed in the last two years. Check
   the date and then the docs.

## Checklist

- I can say when the inputs are known, when the answer is used, and so why this is batch,
  online or something else.
- I checked whether precomputing the answers would do.
- The batch job takes its date as an argument, replaces its own partition, and gives the same
  table when run twice.
- Every prediction carries the model version.
- Scoring a known month through the deployed route gives the known error.
- I measured time per call, the slow tail, and peak demand, and sized from those.
- The image has an exact version tag and was built for the right processor.
- The workload has its own identity with only the permissions it uses, and there are no keys in
  the code or image.
- Only the intended callers can reach the service.
- Readiness waits for the model; the number of copies has a maximum.
- New models go through shadow or canary first, and rollback has been rehearsed.
- There is a written target for reliability, and a fallback when the model doesn't answer.
- A budget alert exists, resources have owners, and test deployments are deleted.

## Go deeper

- [Google's SRE book: service level objectives](https://sre.google/sre-book/service-level-objectives/),
  a clear account of how to choose indicators and targets, free online.
- [Google's SRE workbook: canarying releases](https://sre.google/workbook/canarying-releases/),
  on how big a canary should be and what to compare.
- [AWS Machine Learning Lens](https://docs.aws.amazon.com/wellarchitected/latest/machine-learning-lens/machine-learning-lens.html),
  [Google's AI and ML perspective](https://docs.cloud.google.com/architecture/framework/perspectives/ai-ml)
  and [Azure's AI workload guidance](https://learn.microsoft.com/en-us/azure/well-architected/ai/get-started):
  each cloud's own design advice. Reading two shows you what is general.
- [Kubernetes overview](https://kubernetes.io/docs/concepts/overview/), when you do need it.
- Pricing pages: [SageMaker AI](https://aws.amazon.com/sagemaker/ai/pricing/),
  [Fargate](https://aws.amazon.com/fargate/pricing/),
  [Cloud Run](https://cloud.google.com/run/pricing),
  [Container Apps](https://azure.microsoft.com/en-us/pricing/details/container-apps/),
  [Azure ML](https://azure.microsoft.com/en-us/pricing/details/machine-learning/).
- [ML Atlas: MLOps and deployment](https://yaksh-patel.github.io/ml-guide/#mlops) and
  [ML Atlas: ML system design](https://yaksh-patel.github.io/ml-guide/#systemdesign), for the
  short version of this part and how the pieces fit into a design.
- The full scripts are `parts/part11_batch.py`, `part11_release.py` and `part11_managed.py`
  in the [companion repo](https://github.com/Yaksh-Patel/ds-pipeline-nyc-taxi).
