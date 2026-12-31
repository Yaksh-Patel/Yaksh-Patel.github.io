---
title: "Part 10: Packaging, beyond the .pkl"
date: 2026-12-28
categories: [ml-systems]
tags: [data-science-pipeline, model-serialization, fastapi, docker]
series: ds-pipeline
part: 10
series_child: true
read_time: 33
excerpt: "What a .pkl leaves out, how it breaks, when it is still fine, and how to turn a fitted model into a checked bundle, a FastAPI service and a Docker image."
---

You have a final model and its sign-off from [Part 9]({{ '/blog/2026/12/28/ds-pipeline-09-tuning-final-model/' | relative_url }}), sitting in one file on one laptop. This part turns it into something another machine can run and another person can trust. Coming in: `duration_model.joblib`, the pipeline that predicts how many minutes a New York taxi trip will take, at pickup. Going out: a checked **bundle** (the model file plus everything needed to use it), an HTTP service in front of it, and a recipe for a container image. Where that image runs is [Part 11]({{ '/blog/2026/12/28/ds-pipeline-11-cloud-deployment/' | relative_url }}). If you took Part 7 or 8, [this section says what changes for you](#if-you-came-from-the-classification-or-unsupervised-track).

<aside class="in-short" aria-label="In short" markdown="1">

**In short** (MAE on May 2024, the test month, in minutes)

- One edit to our own code, same model file: the error went from 4.30 to 4.48 with no error message. [The code is there, but different](#2-the-code-is-there-but-different)
- Loading a pickle can run any code inside it. Load only files you made. [Loading runs whatever the file says](#4-loading-runs-whatever-the-file-says)
- A service on UTC time instead of New York time would miss by 5.49 instead of 4.30. [Ship the features with the model](#ship-the-features-with-the-model)
- The model takes 0.34 ms of about 4.1 for one trip. The rest is table work around it. [Where the time goes](#where-the-time-goes)
- A half-second task in an `async def` endpoint kept a health check waiting 459 ms. In a plain `def` it took 2 ms. [Threads, workers and async](#threads-workers-and-async)
- Docker was not run. Its files follow the docs. [Docker from zero](#docker-from-zero)

</aside>

<details class="toc" markdown="1">
<summary>On this page</summary>

* toc
{:toc}

</details>

## What you are really handing over

The classic handoff is a message that says "here's the model" with a `.pkl` attached. The person who receives it then has to ask, or guess, all of this:

| They need | Why | Where it should live |
|---|---|---|
| The fitted model | It makes the predictions | A model file |
| The feature code | The trees expect 14 prepared numbers, and nobody has those at pickup | An installable package, versioned with the model |
| Reference data | The zone-to-borough table is part of the features | Next to the model file |
| Exact package versions | Fitted objects depend on the library that made them | A lockfile and the model's metadata |
| The input rules | Which fields, which units, what may be missing | A schema |
| What the output means | Minutes? Seconds? A log? | Metadata |
| Which data trained it | To reproduce it, and to know its blind spots | A reference to a fixed snapshot |
| How good it was, on what | To notice when it gets worse | Metadata and the model card |
| Proof it is the right file | Files get overwritten and renamed | A hash |

The fitted model is one row out of nine, and a handoff can fail on any of the other eight. So the question "which file format should I use?" matters, and it comes second.

## What a pickle is

**Serialising** means turning an object in memory into bytes you can store. **Pickle** is Python's built-in way to do it. People imagine a pickle as a photograph of the object. It is closer to a recipe: a small program that says "import this class, make an empty one, now fill it with these values". Loading the file runs that program.

`joblib.dump` is pickle with better handling of large NumPy arrays and easy compression. `cloudpickle` can also store functions and classes you defined in a notebook, by including their code. All three share pickle's strengths and its problems, whatever the file is called: `.pkl`, `.pickle`, `.joblib`.

You can watch the imports happen by overriding one method of the unpickler:

```python
import pickle, tempfile
import joblib

class Spy(pickle.Unpickler):
    seen = []
    def find_class(self, module, name):
        self.seen.append(f"{module}.{name}")
        return super().find_class(module, name)

model = joblib.load("artifacts/duration_model.joblib")
with tempfile.TemporaryFile() as f:
    pickle.dump(model, f, protocol=5)
    f.seek(0)
    Spy(f).load()
print(sorted(set(Spy.seen)))
```

For our pipeline this prints 27 names: pandas (8), NumPy (6), scikit-learn (4), pyarrow (3), LightGBM (2), Python's own `collections` and `builtins` (3), and `taxi.features.ZonePairHistory`, the class that learned each route's usual time.

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds10-pickle.html %}</div>
  <figcaption>The file holds the learned numbers. The code that uses them is only named, and must already be on the machine that loads it.</figcaption>
</figure>

## Five ways it breaks

I ran the first four on the real model file or a tiny stand-in, and measured the fifth.

### 1. The code isn't there

I loaded the file in a fresh Python process that had every installed library but not our own `taxi` package:

```text
ModuleNotFoundError: No module named 'taxi'
```

The notebook version of this is worse, because it works for you all day. Define a function in a notebook or script, put it in a `FunctionTransformer`, and dump it. The file records the function as `__main__.add_rush_hour`, meaning "whatever script is running". In any other process:

```text
AttributeError: Can't get attribute 'add_rush_hour' on <module '__main__' ...>
```

The fix for both is the same: anything that ends up inside a model lives in a module, in a package you can install.

There was a surprise here too. In a clean environment with scikit-learn, LightGBM, pandas, NumPy and joblib, the load still failed: `No module named 'pyarrow'`. Our feature code never imports pyarrow. But pandas 3 stores text in Arrow arrays when pyarrow is installed, our fitted route table has text column names, and so the pickle needs it. Loading the file in an empty environment is the reliable way to find a hidden dependency like this.

### 2. The code is there, but different

This is the one that worries me most, because there's no error. The file stores the *name* of our class, so it uses whatever version of that class it finds.

`ZonePairHistory` has a rule for rare routes: with too few training trips, use the pickup zone's usual time. I simulated a colleague "simplifying" that to the overall median, then loaded the very same file, byte for byte. It loaded without a word. On the 100,000 trips from May 2024, the test month (used here only to measure; nothing about the model was chosen on it):

| | Before the edit | After the edit |
|---|---:|---:|
| Mean absolute error (MAE), all trips | 4.30 min | 4.48 min |
| MAE on the 4,250 trips on rare routes | 10.41 min | 14.59 min |
| Trips whose prediction moved by over a minute | | 3,735 |
| Largest change to one prediction | | 60.6 min |

The overall error moves by 0.18 minutes, small enough to be put down to a bad month. A hash of the model file would pass too: the file didn't change. What catches it is versioning the code with the model, and storing a few inputs with their expected outputs. Both are below.

### 3. The libraries are a different version

scikit-learn is blunt about this: there are [no supported ways](https://scikit-learn.org/stable/model_persistence.html) to load a model trained with a different version. I loaded our file, made with 1.10.0, under 1.9.0 and under 1.7.2. Both printed warnings like this one:

```text
InconsistentVersionWarning: Trying to unpickle estimator OrdinalEncoder
from version 1.10.0 when using version 1.9.0. This might lead to breaking
code or invalid results. Use at your own risk.
```

Then I compared 20,000 predictions, and they were identical in both cases. That's an honest result, and it is the trap. It worked for these simple steps, this time. Another version may rename an attribute, and then you get a crash if you're lucky and a wrong number if you aren't. Turn the warning into an error wherever a model is loaded for real:

```python
import warnings
from sklearn.exceptions import InconsistentVersionWarning

warnings.simplefilter("error", InconsistentVersionWarning)
```

### 4. Loading runs whatever the file says

A pickle can name any function, not only a class. Here is one that isn't a model at all:

```python
import pickle

class NotAModel:
    def __reduce__(self):
        # "to rebuild me, call this function with these arguments"
        return (print, ("this line was printed by loading a file",))

with open("model.pkl", "wb") as f:
    f.write(pickle.dumps(NotAModel()))

with open("model.pkl", "rb") as f:
    pickle.load(f)
# this line was printed by loading a file
```

The file is 79 bytes. Mine calls `print`. Somebody else's could call anything your account is allowed to do, before you've looked at a single attribute of the "model". Inspecting the object after loading is too late. The [Python docs](https://docs.python.org/3/library/pickle.html) carry the same warning: only unpickle data you trust.

So load pickles only from a source you control: your own training job, your own registry. Never from an email, a forum, or a public model page. The same docs show how to restrict `find_class` to an allow-list, and my test version did refuse the file above ("builtins.print is not allowed"). It's a useful extra lock, but a real pipeline needs a long list, and long lists get loosened. Trust in the source comes first.

### 5. Only Python can read it, and it can get big

A Java or Go service can't use a pickle. Size is the smaller problem: ours is 8.1 MB, nearly all of it trees, and `joblib.dump(model, path, compress=3)` brings it to 2.9 MB. A random forest grown to full depth on millions of rows can be far bigger, which slows every start-up and deploy.

## When a .pkl is fine, and how to use it well

All that said, I still use one here. A pickle is a good choice when the same team writes it and reads it, both sides are Python, and the environment is pinned. It keeps the *whole* pipeline, custom steps included, with no conversion that might change an answer. The alternatives each give up part of that.

The rules that make it safe enough:

1. **Trusted source only.** It comes from your training job, through storage that few accounts can write to.
2. **No code in `__main__`.** Every custom class lives in an installable package.
3. **Pin the environment** it was made in, and check the versions at load.
4. **Hash it.** A hash (here SHA-256) is a short fingerprint of the bytes: change one byte and the hash changes.
5. **Write a metadata file beside it.** Version, data, metrics, units.
6. **Store golden rows:** a few inputs with the outputs the model gave on the day it was saved. Replay them at every load.
7. **Keep the training code and data reference,** because one day the answer to "it won't load" will be "retrain it".

## Turn the file into a bundle

A bundle is one folder that travels as a unit:

```text
bundle/
  model.joblib     8.1 MB   the fitted pipeline
  boroughs.json    4.8 kB   zone id -> borough, needed to build features
  metadata.json    2.0 kB   everything else
```

Here is the metadata for ours, shortened:

```json
{
  "name": "taxi-duration",
  "version": "1.0.0",
  "python": "3.13.15",
  "packages": {"scikit-learn": "1.10.0", "lightgbm": "4.7.0", "pandas": "3.1.2",
               "numpy": "2.5.5", "pyarrow": "26.0.1", "joblib": "1.6.0"},
  "files": {"model.joblib": "4953b250...", "boroughs.json": "86e96ef0..."},
  "output": "predicted trip duration in minutes, at pickup",
  "trained_on": {"months": ["2024-01", "2024-02", "2024-03", "2024-04"], "rows": 400000,
                 "sha256": {"2024-01": "2ad8517e...", "...": "..."}},
  "metrics": {"test_month": "2024-05", "mae_min": 4.303},
  "golden": {"inputs": ["4 trips"], "outputs": [7.862, 6.882, 41.014, 55.537]}
}
```

I picked the four golden trips to cover different paths through the code: an ordinary trip, one with no passenger count, a late-night airport run, and a route too rare to have its own history. That last one is there for the silent edit in failure 2, and my first choice for it was wrong. I had picked a trip from a zone with no history at all, where the old rule and the "simplified" one give the same answer, so the bundle loaded happily with the edited code. A rare route from JFK airport, a zone with plenty of history, caught it. Test your golden rows by breaking the code on purpose.

Loading checks first, unpickles second and replays the golden rows third:

```python
def load(folder, expected_sha256=None):
    meta = json.loads((folder / "metadata.json").read_text())

    # right files?
    for name, want in meta["files"].items():
        if sha256(folder / name) != want:
            raise BundleError(f"{name} does not match the hash in metadata.json")
    if expected_sha256 and meta["files"]["model.joblib"] != expected_sha256:
        raise BundleError("model.joblib is not the file this deployment was approved for")

    # right libraries?
    wrong = {p: (want, version(p))
             for p, want in meta["packages"].items() if version(p) != want}
    if wrong:
        raise BundleError(f"package versions differ (saved with, running): {wrong}")

    model = joblib.load(folder / "model.joblib")
    table = json.loads((folder / "boroughs.json").read_text())
    boroughs = {int(k): v for k, v in table.items()}

    # right answers?
    got = model.predict(to_frame(meta["golden"]["inputs"], boroughs))
    if not np.allclose(got, meta["golden"]["outputs"], atol=1e-6):
        raise BundleError("the model loads but no longer gives the answers it was saved with")
    return Bundle(model, boroughs, meta)
```

`version` comes from `importlib.metadata`. The whole file, with its imports and the matching `save`, is `service/bundle.py` in the [companion repo](https://github.com/Yaksh-Patel/ds-pipeline-nyc-taxi), and the scripts behind this post are `parts/part10_*.py`.

Be clear about what the hash buys you. A hash stored *beside* the file catches accidents: half-finished uploads, the wrong file copied. It doesn't stop an attacker, who would change both. For that, the expected value has to come from somewhere the bundle's writer can't reach, which is why `load` also takes `expected_sha256`. The deployment sets it, from the value recorded when the model was approved. It covers `model.joblib`, the one file in the folder that can run code when loaded; the other two are JSON.

Two limits. If `expected_sha256` is left out, `load` skips that comparison and you are back to catching accidents only. The service below logs a warning when that happens, and in production I'd make the value compulsory. And a matching hash proves the file is the one that was approved, not that it is harmless: if the training job itself was compromised, you have pinned a bad file very precisely. The hash narrows the question to "do I trust what produced this?", which is rule 1 again. Signing the files goes one step further, by tying them to who produced them.

## Put the feature code in a package

The class inside the pickle has to be importable, so it needs to be installable. Our project already has a `pyproject.toml` ([Part 2]({{ '/blog/2026/12/28/ds-pipeline-02-framing-and-setup/' | relative_url }}) covers the layout), so building a **wheel**, Python's ready-to-install package file, is one command:

```bash
pip wheel --no-deps -w dist .
# dist/taxi-0.1.0-py3-none-any.whl
```

That's 6.8 kB, and once our package is installed, failure 1 goes away: the model loads. Give the package a new version whenever a class inside the model changes, and record that version with the model. For several teams, publish it to a private package index. For one service, building it inside the image, as we do below, is enough.

## Ship the features with the model

**Training/serving skew** means the live service builds features differently from training. The model is fine, its inputs aren't, and nothing raises an error. It often starts when somebody rewrites the training SQL in another language for the service. [Part 5]({{ '/blog/2026/12/28/ds-pipeline-05-features/' | relative_url }}) covers the feature side. Here is what two easy slips would cost our model.

**The clock.** The training data is in New York time. Servers usually run in UTC, four hours ahead in May. If the service took the hour and weekday from a UTC clock, MAE on the test month would go from 4.30 to 5.49 minutes, and 67% of predictions would move by more than a minute.

**The text "N/A".** In the city's zone table, zone 265 has the borough `N/A`. DuckDB, which built the training data, reads that as text. pandas, by default, reads it as a missing value. Only 406 of the 100,000 test trips touch that zone, but their predictions shift by 2.5 minutes on average, and by 27 at worst. You'd never see it in the overall error.

Three defences, strongest first:

1. **Put the features inside the pipeline object.** Our route history and category encoding are pipeline steps, so they travel with the model.
2. **Have exactly one function** from raw request to model columns, shipped in the service's code. Ours is `to_frame`.
3. **Test that the two paths agree.** Take real rows from the training table's code, rebuild them through the service's path, and compare every column:

```python
def test_service_features_equal_training_features(may):
    d = may.sample(5_000, random_state=0).reset_index(drop=True)
    ...  # `asked`: the same trips, with only the fields a caller would send
    built = bundle.to_frame(asked.to_dict("records"), boroughs)
    pd.testing.assert_frame_equal(built, d[list(built)], check_dtype=False)
```

In our project the hour and weekday are computed in SQL for training and in pandas for serving, so this test does real work. Features that need a live database, such as "trips from this zone in the last hour", are where a feature store starts to earn its keep.

## The other formats

**A safer Python format: skops.** It stores scikit-learn objects without pickle, and refuses to load any type you haven't approved. You ask what's in the file, read the list, then allow it:

```python
import skops.io as sio

sio.dump(model[1:], "model.skops")    # encoder + LightGBM
unknown = sio.get_untrusted_types(file="model.skops")
print(unknown)
# ['collections.OrderedDict', 'lightgbm.basic.Booster',
#  'lightgbm.sklearn.LGBMRegressor']

# only after reading that list:
part = sio.load("model.skops", trusted=unknown)
```

Predictions matched exactly on 100,000 trips. But notice the `[1:]`. The *whole* pipeline failed with a `TypeError`, because our history step keeps pandas tables inside and skops couldn't store them. Keeping fitted state in plain NumPy arrays avoids that, and it's a good habit for any custom step. skops still needs the same library versions as training.

**The library's own format.** LightGBM, XGBoost and CatBoost each save to a file of their own, readable from other languages too. It holds the trees and nothing around them:

```python
import lightgbm as lgb

model[-1].booster_.save_model("booster.txt")    # 8.0 MB of text
native = lgb.Booster(model_file="booster.txt")
```

This is the most durable way to keep a boosted model for years. XGBoost's docs [say the same](https://xgboost.readthedocs.io/en/stable/tutorials/saving_model.html) about its own format against pickle. Your feature steps then need a home of their own.

**ONNX** (Open Neural Network Exchange) describes a model as a graph of standard operations. Any language with an ONNX runtime can run it, with no Python and no scikit-learn. I converted only the last step of the pipeline, the 500 trees:

```python
import numpy as np
import onnxruntime as ort
from onnxmltools.convert import convert_lightgbm
from onnxmltools.convert.common.data_types import FloatTensorType

proto = convert_lightgbm(model[-1], initial_types=[("X", FloatTensorType([None, 14]))],
                         target_opset=15)
session = ort.InferenceSession(proto.SerializeToString(), providers=["CPUExecutionProvider"])

# trips: a table of pickup columns. The features are still built in Python.
X = model[:-1].transform(trips)
minutes = session.run(None, {"X": X.astype(np.float32)})[0].ravel()
```

So this is not yet a Python-free model. The route history and the category encoding still run in Python, and both sides of the comparison below were fed the same prepared columns. To drop Python altogether, those two steps would have to be rebuilt as ONNX operations or rewritten in the serving language, and then tested against training like any other second copy of the features.

The largest difference over 100,000 trips was under 0.0001 minutes. It isn't exactly zero because ONNX uses 32-bit numbers here and LightGBM uses 64-bit. Usually that's harmless. Occasionally a value lands on the other side of a split and one prediction jumps, which the [sklearn-onnx docs](https://onnx.ai/sklearn-onnx/auto_tutorial/plot_ebegin_float_double.html) explain. So always compare the converted model with the original on real rows, and look at the maximum gap as well as the mean.

It is quick: 0.009 ms for one row against 0.21 ms through LightGBM's scikit-learn wrapper, and 8.4 ms against 30 ms for a thousand rows, one thread each. Much of the one-row gap is the wrapper: calling the booster directly took 0.029 ms. Before you get excited about any of these, see [where the time goes](#where-the-time-goes).

**Others you will meet:**

- **PMML**, an older XML standard, still found where a rules engine or a Java system scores the models. [sklearn2pmml](https://github.com/jpmml/sklearn2pmml) converts scikit-learn pipelines.
- **safetensors** holds arrays of numbers and no code, so loading it can't run anything. It's [widely used](https://huggingface.co/docs/safetensors/index) for sharing neural network weights. You need the model's code separately.
- **PyTorch:** `torch.export` captures a network as an [`ExportedProgram`](https://docs.pytorch.org/docs/2.16/user_guide/torch_compiler/export.html), which runs without the original class. It replaces TorchScript, which PyTorch [marks as deprecated](https://docs.pytorch.org/docs/2.9/jit.html). A plain `torch.save` file is a pickle underneath. `torch.load` now defaults to `weights_only=True`, which limits what it will unpickle, so don't switch that off for a file you didn't make.

## Which format when

| Situation | Use | You give up |
|---|---|---|
| Same team, Python both sides, custom steps | joblib in a checked bundle | Safety with untrusted files |
| scikit-learn model from outside your team | skops, after reading its type list | Some custom steps |
| Boosted trees, kept for years or read from another language | The library's own format | The feature steps |
| No Python in production, or very tight latency | ONNX | Easy custom steps, exact equality |
| An existing rules engine that reads PMML | PMML | Newer model types |
| Neural network weights to share | safetensors | The architecture, shipped as code |
| PyTorch network to deploy | `torch.export`, or ONNX | Free-form Python control flow |
| Many models, many people | Any of these, inside a registry | A little set-up time |

A linear model has one more option: write down the coefficients. A formula in a SQL query is a perfectly good deployment.

If you want one answer for a model like ours: keep the joblib file, and never hand it over bare. Put it in a checked bundle, version the feature code with it, and record the bundle in a registry, which is the next section. I'd also save the trees in the library's own format beside it, as the copy that will still open after years of upgrades. Reach for skops when a file crosses a boundary of trust, and for ONNX when production can't run Python or a measured latency target needs it.

## MLflow models and registries

Most of what the bundle does by hand, [MLflow](https://mlflow.org/docs/latest/ml/model/) does as a standard. An MLflow model is a folder with the model file, the package requirements, a **signature** (input and output columns with types) and an example input. I ran this against a local SQLite database:

```python
import mlflow
from mlflow.models import infer_signature

mlflow.set_tracking_uri("sqlite:///mlflow.db")
inputs = trips[["PULocationID", "DOLocationID", "pu_borough", "do_borough", "VendorID",
                "passenger_count", "hour", "dow", "is_weekend", "is_night"]].head(5)
with mlflow.start_run():
    info = mlflow.sklearn.log_model(
        model, name="model",
        registered_model_name="taxi-duration",
        signature=infer_signature(inputs, model.predict(inputs)),
        input_example=inputs,
        serialization_format="cloudpickle",
        code_paths=["src/taxi"],    # copies our package in
    )

client = mlflow.MlflowClient()
client.set_registered_model_alias("taxi-duration", "champion", info.registered_model_version)
champion = mlflow.pyfunc.load_model("models:/taxi-duration@champion")
```

The signature works as a guard: calling `champion.predict` without the vendor column gave `Model is missing inputs ['VendorID']` instead of a strange error from deep inside. The MLflow version I used (3.19) saves with skops by default outside Databricks. I asked for cloudpickle, because skops can't store our history step, and MLflow printed a warning about running arbitrary code. Fair enough.

A **registry** is the shared list of models: name, version, who made it, from which run, and which version is live. The live one is marked by an **alias**, a movable label. Services load `taxi-duration@champion`, and promoting a new version, or rolling back, means moving the label. Older tutorials use stages named Staging and Production. Those have been [deprecated since MLflow 2.9](https://mlflow.org/docs/latest/ml/model-registry/workflow/), so use aliases.

The three big clouds each have one:

| Cloud | Registry, and how it groups versions | How a version is marked or promoted |
|---|---|---|
| AWS | [Amazon SageMaker AI Model Registry](https://docs.aws.amazon.com/sagemaker/latest/dg/model-registry.html): model groups holding versions | An approval status on each version |
| Google Cloud | [Model Registry](https://docs.cloud.google.com/gemini-enterprise-agent-platform/machine-learning/model-registry/introduction) on Gemini Enterprise Agent Platform (formerly Vertex AI): a model with versions | Aliases, with one `default` |
| Azure | [Azure Machine Learning](https://learn.microsoft.com/en-us/azure/machine-learning/concept-machine-learning-registries-mlops) workspace models, and registries to share across workspaces: a named model with versions | Promotion from a workspace to a registry |

With one model and one service, a versioned folder in cloud storage is a registry. Start there. Move when people begin asking which version is live and nobody is sure.

## A service with FastAPI

Now something has to answer when an app asks "how long will this trip take?". An **API** (application programming interface) over HTTP lets any language ask. [FastAPI](https://fastapi.tiangolo.com/) is a Python web framework that builds one from type hints, checks every input, and writes the documentation page for you. **Uvicorn** is the server program that runs it.

These blocks are the main parts of `service/app.py`. First, the contract. **Pydantic** classes describe what comes in and what goes out:

```python
import logging, os
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator

from service.bundle import load, to_frame

log = logging.getLogger("uvicorn.error")
NEW_YORK = ZoneInfo("America/New_York")
Zone = Annotated[int, Field(ge=1, le=265, description="TLC taxi zone id")]

class Trip(BaseModel):
    # a misspelt field is an error, not a silent None
    model_config = ConfigDict(extra="forbid")

    pickup_zone: Zone
    dropoff_zone: Zone
    pickup_at: datetime = Field(description="New York local time, or any time with a UTC offset")
    vendor_id: Annotated[int, Field(ge=1, le=7)] = 2
    passenger_count: Annotated[int, Field(ge=0, le=9)] | None = None

    @field_validator("pickup_at")
    @classmethod
    def new_york_time(cls, v: datetime) -> datetime:
        return v.astimezone(NEW_YORK).replace(tzinfo=None) if v.tzinfo else v

class Batch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    trips: Annotated[list[Trip], Field(min_length=1, max_length=1000)]

class Prediction(BaseModel):
    duration_min: float
    route_seen: bool    # False: too few training trips, a fallback was used

class PredictResponse(Prediction):
    model_version: str

class BatchResponse(BaseModel):
    model_version: str
    predictions: list[Prediction]
```

The caller sends only what a booking app knows. The hour, the weekday and the boroughs are our job. `extra="forbid"` matters more than it looks: if somebody sends `passengers` instead of `passenger_count`, the default behaviour is to ignore it and predict as if the count were missing. And if somebody sends `trip_distance`, which isn't known at pickup, they get told no.

Next, load the model once, at start-up:

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load once, before the first request. A bad bundle stops the process here."""
    folder = Path(os.getenv("MODEL_DIR", "artifacts/part10/bundle"))
    approved = os.getenv("MODEL_SHA256")
    if not approved:
        log.warning("MODEL_SHA256 is not set: the model file is checked only against its own metadata")
    b = load(folder, approved)
    b.model.set_params(model__n_jobs=1)  # one thread per request; scale with processes
    app.state.bundle, app.state.routes = b, b.routes()
    log.info("serving %s %s", b.meta["name"], b.meta["version"])
    yield
    app.state.bundle = None

app = FastAPI(title="Taxi trip duration", version="1.0.0", lifespan=lifespan)
```

`MODEL_SHA256` is the approved hash from the bundle section, handed in by the deployment. Code before `yield` runs before any request is accepted. If the bundle fails a check, the process exits. In a rolling deployment the new copy then never becomes ready, and the old version keeps serving, which is exactly what you want from a bad deploy.

Then the endpoints:

```python
def score(trips: list[Trip]) -> list[Prediction]:
    b = app.state.bundle
    minutes = b.model.predict(to_frame([t.model_dump() for t in trips], b.boroughs))
    return [
        Prediction(
            duration_min=round(float(m), 2),
            route_seen=(t.pickup_zone, t.dropoff_zone) in app.state.routes,
        )
        for m, t in zip(minutes, trips, strict=True)
    ]

@app.get("/health")
def health() -> dict:
    return {"status": "ok"}

@app.get("/ready")
def ready() -> dict:
    b = getattr(app.state, "bundle", None)
    if b is None:
        raise HTTPException(503, "model not loaded")
    return {"status": "ready", "model": b.meta["name"], "model_version": b.meta["version"]}

@app.post("/predict")
def predict(trip: Trip) -> PredictResponse:
    return PredictResponse(**score([trip])[0].model_dump(),
                           model_version=app.state.bundle.meta["version"])

@app.post("/predict/batch")
def predict_batch(batch: Batch) -> BatchResponse:
    return BatchResponse(model_version=app.state.bundle.meta["version"],
                         predictions=score(batch.trips))
```

Run it from the project folder and ask:

```bash
uvicorn service.app:app --port 8080

curl -X POST localhost:8080/predict -H "Content-Type: application/json" \
  -d '{"pickup_zone": 162, "dropoff_zone": 170, "pickup_at": "2024-05-21T17:37:32", "passenger_count": 2}'
# {"duration_min":7.86,"route_seen":true,"model_version":"1.0.0"}
```

FastAPI's interactive docs are at `localhost:8080/docs`.

Some choices in there deserve a reason:

- **`/health` and `/ready` answer different questions.** Health means "is this process alive?", and a failure should lead to a restart. Ready means "should it get traffic now?", and a failure should only take it out of rotation. Never let health depend on a database: when the database blinks, every copy gets restarted at once. Here both turn true together, because loading happens first. They separate as soon as you add an outside dependency.
- **The model version is in every response.** When a prediction looks odd three weeks later, you'll know which model said it. [Part 13]({{ '/blog/2026/12/28/ds-pipeline-13-monitoring/' | relative_url }}) builds on this.
- **`route_seen` is honest about fallbacks.** For a rare route the model still answers, using the pickup zone's history. The error on those trips was more than twice the average, so the caller deserves to know.
- **Errors tell the caller little and the log a lot.** Bad input gets a 422 that names the field. For anything unexpected, a small handler returns a 500 that says only "internal error" and writes the full traceback to the log.
- **There's no login here.** Put this behind a gateway or a private network. Part 11 covers that.

## Test the contract

FastAPI's `TestClient` calls the app in memory, with no server and no network. The tests build a small bundle from synthetic trips, so all but one run on a machine that has never seen the taxi data:

```python
@pytest.mark.parametrize("change", [
    {"pickup_zone": 0},
    {"pickup_zone": 999},
    {"pickup_at": "yesterday"},
    {"passenger_count": -1},
    {"passengers": 2},           # misspelt field
    {"trip_distance": 3.2},      # not known at pickup, so not accepted
])
def test_bad_input_is_refused(client, change):
    assert client.post("/predict", json=TRIP | change).status_code == 422

def test_utc_time_becomes_new_york_time(client):
    utc = client.post("/predict", json=TRIP | {"pickup_at": "2024-01-16T22:30:00Z"}).json()
    assert utc == client.post("/predict", json=TRIP).json()
```

`TRIP` is a valid request at 17:30 New York time. The full file, `tests/test_service.py`, runs 17 checks. They also cover batch order, the size limit, a tampered model file, a file that isn't the approved one, a wrong package version, and that an internal error doesn't leak its message. All 17 pass. Create the client with `with TestClient(app) as client:`, because without `with` the start-up code never runs and there's no model. [Part 12]({{ '/blog/2026/12/28/ds-pipeline-12-cicd/' | relative_url }}) runs these on every change.

## Where the time goes

**Latency** is how long one request takes. Report percentiles: p50 is the typical request, and one request in twenty is slower than p95. I timed each step inside the service for 500 single trips.

<figure class="sketch sketch--wide">
  {% include run-label.html run="yes" text="500 single trips, on my laptop" %}
  <div class="sketch-frame">{% include diagram-ds10-time.html %}</div>
  <figcaption>One prediction, to scale. The model itself is the small green end; the rest is pandas and scikit-learn preparing a single row.</figcaption>
</figure>

The 500 trees take 0.34 ms of about 4.1. The rest is pandas and scikit-learn doing table work on a table of one row. Checking the JSON with Pydantic takes under 0.01 ms, too small to draw. So converting the model to ONNX, the famous speed-up, would save under a tenth here. If I needed a faster service, I'd replace the pandas join with a dictionary lookup first. Measure before you optimise, because the slow part is often not the model.

The same fact makes batching cheap. Over HTTP on my laptop, one trip took 6.6 ms (p50), and a batch of 1,000 took 45 ms. If the caller has many trips, let them send many.

These timings come from a busy Mac (Apple M2 Pro, with other jobs running), so read the proportions and ignore the last digit.

### Three figures for one trip

{% include run-label.html run="yes" text="on my laptop, the typical (median) call" %}

| One trip takes | What is timed | Where |
|---|---|---|
| 2.9 ms | the pipeline's `predict`, on a table that already exists | [Part 11]({{ '/blog/2026/12/28/ds-pipeline-11-cloud-deployment/#size-it-before-you-rent-it' | relative_url }}) |
| about 4.1 ms | the same, plus building that table from the request | the picture above, inside the service |
| 6.6 ms | the same, plus the web server, the JSON and the client | the paragraph above, over HTTP |

Three figures for "one trip" appear in this series, and they measure different things. Part 11 quotes 2.9 ms: the pipeline's `predict` call alone, on a table that already exists, as a batch job would have it. That agrees with the three pipeline steps in the picture above, which add up to 3.0 ms. My 4.1 ms adds building that table from the request's fields. The 6.6 ms adds the web server, the JSON in both directions and the client that timed it.

## Threads, workers and async

FastAPI offers two ways to write an endpoint, and one combination hurts.

- **`def`**: FastAPI runs the function in a pool of threads. Other requests carry on.
- **`async def`**: the function runs on the **event loop**, the single thread that juggles all requests. It's excellent for code that mostly waits (`await` a database). Code that computes, like `model.predict`, holds the loop, and nobody else is served.

I put a half-second task behind each kind and sent a health check while it ran. With `def`, the check came back in 2 ms. With `async def`, it waited 459 ms. In production, that's how a slow batch gets a healthy service restarted. **Use plain `def` for prediction endpoints.**

Threads don't make Python code compute faster, though. In a standard Python build, only one thread at a time runs Python code. With one process, going from 1 to 8 simultaneous callers took throughput from 143 to 165 requests a second, while the typical wait went from 7 to 47 ms. The requests were mostly queueing. Two processes, or **workers**, gave 294 requests a second with 8 callers.

So scale with processes: `uvicorn ... --workers 2` on a single machine. In a cluster, [FastAPI's own advice](https://fastapi.tiangolo.com/deployment/docker/) is one process per container and more containers. Each process holds its own copy of the model, and one process of ours used about 220 MB of memory. Set the model's own threads to 1, or every worker will try to use several cores at once.

## Other ways to serve

{% include run-label.html run="part" text="FastAPI; the other rows are from the docs, December 2026" %}

| Tool | What it adds | Consider it when |
|---|---|---|
| FastAPI | Nothing hidden; you write it all | One or a few models, custom logic |
| [MLflow serving](https://mlflow.org/docs/latest/ml/deployment/deploy-model-locally/) | An endpoint from a logged model in one command | You already log models there |
| [BentoML](https://github.com/bentoml/BentoML) | Packaging, automatic batching, image building | You want a framework to own the serving code |
| [KServe](https://www.cncf.io/projects/kserve/) | Model endpoints as Kubernetes objects, with autoscaling | You already run Kubernetes, many models |
| [NVIDIA Dynamo-Triton](https://developer.nvidia.com/dynamo-triton) (was Triton Inference Server) | High-throughput serving, strongest on GPUs | Neural networks at volume |
| Cloud endpoints | The server is managed for you | See Part 11 |

BentoML [joined Modular](https://modular.com/blog/bentoml-joins-modular) in February 2026, and the project stays open source. TorchServe appears in many tutorials, but its [repository was archived](https://github.com/pytorch/serve) in August 2025 and is no longer maintained. Don't start anything new on it.

## Docker from zero

The service works on my machine. It needs the right Python, 26 packages, a system library, our own package and the bundle. A **container** packs all of that so it runs the same elsewhere.

- An **image** is a read-only package: a small Linux file system with your program inside, plus the command to start it.
- A **container** is a running copy of an image. Start ten from one image if you like. What a container writes to its own disk disappears when it's removed.
- A **Dockerfile** is the recipe for an image. Each instruction that changes files adds a **layer**, and unchanged layers are reused from a cache.
- An **image registry** is where images are stored and pulled from, such as Docker Hub or your cloud's own.

A container isn't a virtual machine. It shares the host's kernel, so it starts quickly, and it's a weaker wall than a VM.

**I haven't run Docker for this post; it isn't installed on this machine.** The files below follow the [Docker docs](https://docs.docker.com/build/building/best-practices/) and [FastAPI's Docker guide](https://fastapi.tiangolo.com/deployment/docker/). What I did run is the same steps by hand on my Mac: an empty virtual environment, the pinned installs, our wheel, and a folder holding only `service/` and `bundle/`. The service came up, passed its golden rows and gave the same 7.86 minutes. That rehearsal catches a missing Python package. It can't check the Linux-only parts.

### Two lockfiles, one set of versions

The project's `requirements.txt` locks everything the series uses, training and tuning tools included: 136 packages, each with an exact version and a hash, for Mac, Linux and Windows. It comes from a short hand-written list:

```bash
uv pip compile requirements.in --universal --python-version 3.13 --generate-hashes -o requirements.txt
```

Serving needs 26 of them. `service/requirements.txt` is cut out of the big file by a small script (`parts/part10_requirements.py`): it starts from the nine packages the service imports, follows their dependencies, and copies the matching entries, hashes included. So the service can't end up on a different scikit-learn from training. When you upgrade, recompile the big one and cut again. A `pip` dry run finds a ready-made Linux build for all 26, on both Intel/AMD and ARM processors, though I haven't installed them on Linux.

`--require-hashes` makes pip refuse any download that doesn't match the lock.

### The Dockerfile

{% include run-label.html run="no" %}

```dockerfile
# syntax=docker/dockerfile:1

# ---- stage 1: install everything into one folder, /venv ----
FROM python:3.13.18-slim-trixie AS build
WORKDIR /build
RUN python -m venv /venv
COPY service/requirements.txt .
RUN /venv/bin/pip install --no-cache-dir --require-hashes -r requirements.txt
COPY pyproject.toml .
COPY src ./src
RUN /venv/bin/pip install --no-cache-dir --no-deps .

# ---- stage 2: the image that ships ----
FROM python:3.13.18-slim-trixie
RUN apt-get update \
 && apt-get install -y --no-install-recommends libgomp1 \
 && rm -rf /var/lib/apt/lists/*
RUN useradd --system --uid 10001 --no-create-home app
WORKDIR /app
COPY --from=build /venv /venv
COPY artifacts/part10/bundle ./bundle
COPY service ./service
ENV PATH=/venv/bin:$PATH MODEL_DIR=/app/bundle PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
USER 10001
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --start-period=20s \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/ready', timeout=2)"]
CMD ["uvicorn", "service.app:app", "--host", "0.0.0.0", "--port", "8080"]
```

Why each piece is there:

- **Two stages.** The first installs things. The second copies only the result, so build leftovers never ship.
- **A slim, pinned base.** `slim` leaves out compilers and most system packages. Pin the full version. A tag can still be moved to a new build, so for strict repeatability add the digest (`@sha256:...`) and let a bot propose updates. I'd avoid `alpine` for data work: it uses a different C library, and scientific packages are more likely to give trouble there.
- **`libgomp1`.** LightGBM needs this system library on Linux, and slim images don't carry it. Without it, expect an error naming `libgomp.so.1`.
- **Only what serving needs.** The serving environment takes 430 MB on my Mac. The full project environment takes 1,320 MB. Smaller images start faster and have less to patch.
- **Our own package, separately.** It isn't in the lockfile, so `pip install --no-deps .` adds it after the locked packages. One gap to know about: to build it, pip downloads setuptools, and that download is outside the lock. For a stricter build, make the wheel in your automated build and copy it in.
- **A newer patch of Python.** The bundle was saved under Python 3.13.15 and the image has 3.13.18. A patch release with the same compiled packages is fine for a pickle, and it carries the security fixes. A different minor version (3.14) would mean a new lockfile and a fresh look at the golden rows.
- **A plain user.** By default a container runs as root. `USER` means a break-in starts with fewer rights. The copied files stay owned by root and readable by everyone, so the service can read its model and can't overwrite it.
- **`0.0.0.0`.** With the default `127.0.0.1`, the service would listen only inside the container and look dead from outside.
- **`CMD` as a list.** That form lets the stop signal reach Uvicorn, so it can shut down cleanly.
- **`HEALTHCHECK`.** Docker calls it on a schedule. Kubernetes ignores it and uses its own probes, pointed at the same two endpoints.

### Order the layers by how often they change

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds10-layers.html %}</div>
  <figcaption>Each column is the same image after one kind of change. Red layers are rebuilt, green ones come from the cache.</figcaption>
</figure>

If the code were copied before the packages were installed, every typo fix would reinstall 26 packages. The same thinking applies inside stage 1: requirements go in before `src`.

### Keep things out

Docker sends files from the project folder to the builder first. A `.dockerignore` file controls what goes along. I prefer to shut everything out and let a few things in, so data and secrets can't slip through:

{% include run-label.html run="no" %}

```text
*
!pyproject.toml
!src
!service
!artifacts/part10/bundle
**/__pycache__
**/*.egg-info
```

The order matters: the last line that matches a file decides. The `!` lines let a folder back in, nested ones included, and the two lines after them take the caches back out. This file is part of what I haven't run, so after your first build, list what arrived with `docker run --rm taxi-duration:1.0.0 ls -R /app`.

Never `COPY` a `.env` file or pass a password as a build argument. Layers keep history: deleting the file in a later step doesn't remove it from the image. Secrets arrive when the container runs, from the environment or a secret manager.

### Model in the image, or fetched at start?

Baking the bundle in, as here, makes one thing to version, test and roll back, and start-up needs no network. Fetching it from a registry suits very large models, or many models behind one service, at the price of a new way to fail at start-up. I'd bake it in until the size hurts. The bundle isn't in Git (`artifacts/` is ignored), so an automated build has to download it from your storage or registry first.

## Build, run and compose

These commands and the Compose file are also not run here. They follow the Docker docs, including the [Compose file reference](https://docs.docker.com/reference/compose-file/services/).

{% include run-label.html run="no" %}

```bash
docker build -t taxi-duration:1.0.0 .
docker run --rm -p 8080:8080 taxi-duration:1.0.0
curl localhost:8080/ready
```

On an Apple Silicon Mac, add `--platform linux/amd64` to the build if the server has an Intel or AMD processor.

**Docker Compose** writes those flags down in a file. It earns its place when you run several containers together, such as the API with a database, and it's handy even for one:

{% include run-label.html run="no" %}

```yaml
services:
  api:
    build: .
    image: taxi-duration:1.0.0
    ports:
      - "127.0.0.1:8080:8080"
    environment:
      # set it to accept only one exact model file
      MODEL_SHA256: ${MODEL_SHA256:-}
    read_only: true
    tmpfs:
      - /tmp
    cap_drop:
      - ALL
    security_opt:
      - no-new-privileges:true
    mem_limit: 1g
```

`docker compose up --build` starts it. The last lines take away things the service never needs: writing to disk, extra system powers, unlimited memory.

## Push it to a registry, and scan it

Your cloud's registry sits next to where the container will run. The commands follow each provider's docs. I haven't run them here, and the capitals are yours to fill in.

{% include run-label.html run="no" %}

```bash
# AWS: Amazon ECR
aws ecr get-login-password --region REGION | \
  docker login --username AWS --password-stdin ACCOUNT.dkr.ecr.REGION.amazonaws.com
docker tag taxi-duration:1.0.0 ACCOUNT.dkr.ecr.REGION.amazonaws.com/taxi-duration:1.0.0
docker push ACCOUNT.dkr.ecr.REGION.amazonaws.com/taxi-duration:1.0.0

# Google Cloud: Artifact Registry
gcloud auth configure-docker LOCATION-docker.pkg.dev
docker tag taxi-duration:1.0.0 LOCATION-docker.pkg.dev/PROJECT/REPO/taxi-duration:1.0.0
docker push LOCATION-docker.pkg.dev/PROJECT/REPO/taxi-duration:1.0.0

# Azure: Azure Container Registry
az acr login --name REGISTRY
docker tag taxi-duration:1.0.0 REGISTRY.azurecr.io/taxi-duration:1.0.0
docker push REGISTRY.azurecr.io/taxi-duration:1.0.0
```

Tag with a version or the Git commit, and deploy that exact tag. `latest` is only a label that moves, and "which `latest` was it on Tuesday?" has no good answer.

An image also ages. The code doesn't change, but new holes are found in the packages inside it, so scan when you build and keep scanning afterwards:

{% include run-label.html run="no" %}

| | Built-in scanning | Notes |
|---|---|---|
| [Amazon ECR](https://docs.aws.amazon.com/AmazonECR/latest/userguide/image-scanning.html) | Basic or enhanced | Basic covers system packages; enhanced, through Amazon Inspector, adds language packages such as Python's, and continuous rescans |
| [Artifact Registry](https://docs.cloud.google.com/artifact-analysis/docs/container-scanning-overview) | Artifact Analysis | Scans on push once you enable it, Python packages included |
| [Azure Container Registry](https://learn.microsoft.com/en-us/azure/container-registry/scan-images-defender) | Microsoft Defender for Cloud | Optional, enabled for the subscription |
| Anywhere | [Trivy](https://trivy.dev/latest/docs/target/container_image/) | `trivy image taxi-duration:1.0.0`, easy to add to automated builds |

The usual cure is dull: move to the newest patch of the base image, rebuild, run the tests, deploy.

<div class="old-anchor" id="classifiers-clusters-and-batch-jobs"></div>

## If you came from the classification or unsupervised track

**Classification.** Bundle the fitted **calibrator** (the step that makes probabilities honest) and the **decision threshold** with the model. A threshold hard-coded in the app is likely to be wrong the day the model is retrained. Return the probability as well as the decision, and store the class order, because `predict_proba` columns follow `model.classes_`.

**Clustering.** Ship the scaler, the centroids and a table of cluster names, all from the same fit. Cluster numbers mean nothing by themselves. I grouped 62 pickup zones into four clusters by their hourly pattern, then refitted with another random seed. The groups were nearly the same (adjusted Rand index 0.92, where 1 means identical), yet not one zone kept its number. If "cluster 2 = nightlife" lives in a dashboard, a refit silently renames everything. Some methods also have no way to place a new point: DBSCAN and t-SNE are examples in scikit-learn. For DBSCAN, one way round is to train a small classifier on the cluster labels and ship that. [Part 8]({{ '/blog/2026/12/28/ds-pipeline-08-unsupervised/' | relative_url }}) has the background.

## Batch jobs, text and large models

**Batch jobs.** If predictions are needed once a night, you don't need a web service at all. Use the same bundle and the same image, with a different command that reads a table, scores it and writes a table. The checks at load stay useful. Part 11 runs a batch job for real.

**Text, images and large models.** The same nine rows apply. The tokeniser or the image resizing is your feature code, and mismatched preprocessing is a classic silent bug. Weights of several gigabytes are better fetched or mounted than baked in.

## Mistakes I'd watch for

1. **Training in a notebook and pickling a function defined there.** It loads for you and for nobody else.
2. **Checking the file and forgetting the code.** The same bytes gave different answers after one edit. Golden rows catch it.
3. **Rewriting features for the service.** Share one function, or test that both paths agree on real rows.
4. **Installing with loose versions.** `pip install scikit-learn` in a Dockerfile can give a different image next month.
5. **Loading the model inside the request.** It works in a demo and adds the full load time to every call.
6. **`async def` around `model.predict`.** One slow call freezes every other request, health checks included.
7. **Speeding up the model before measuring.** Here it was under a tenth of the time.
8. **Shipping the training environment.** Ours is three times the size of what serving needs.

## Checklist

- Every custom class in the model is in an installable, versioned package.
- The model loads in an empty environment built only from the lockfile.
- The bundle holds the model, its reference data and metadata: version, packages, data, metrics, units.
- File hashes are checked before unpickling, and the approved hash comes from outside the bundle.
- Golden rows, awkward cases included, are replayed at every start.
- Pickles come only from our own training job.
- Any converted model (ONNX or other) was compared with the original on real rows, maximum gap included.
- One function builds features for serving, and a test compares it with training.
- Inputs are validated, unknown fields are refused, and batch size is limited.
- Every response carries the model version.
- Prediction endpoints use `def`, the model loads once, and its threads are set to 1.
- The image is multi-stage, pinned, non-root, and contains no data or secrets.
- The image is tagged with a version or commit, and scanned at build and afterwards.

## Go deeper

- [scikit-learn: Model persistence](https://scikit-learn.org/stable/model_persistence.html). The official comparison of pickle, joblib, skops and ONNX, with its version policy.
- [Python docs: pickle](https://docs.python.org/3/library/pickle.html). How it works, the security warning, and restricting what can be loaded.
- [skops: Secure persistence](https://skops.readthedocs.io/en/stable/persistence.html). The trust-list workflow and its limits.
- [FastAPI: Concurrency and async / await](https://fastapi.tiangolo.com/async/). A clear, patient explanation of `def` against `async def`.
- [Docker: Building best practices](https://docs.docker.com/build/building/best-practices/). Short, and worth rereading after your first image.
- [Docker: Multi-stage builds](https://docs.docker.com/build/building/multi-stage/). The two-stage pattern, step by step.
- [ML Atlas: MLOps & Deployment](https://yaksh-patel.github.io/ml-guide/#mlops). My study notes on how packaging fits with serving, registries and monitoring.
